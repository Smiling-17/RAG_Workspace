from __future__ import annotations

import gc
import shutil
import tempfile
import time
from pathlib import Path

from core.vector_store import build_or_load_vectorstore
from web_app.bootstrap import get_app_paths
from web_app.models import DocumentRecord, PendingLibraryChange
from web_app.utils import friendly_datetime, humanize_bytes


def list_documents() -> list[DocumentRecord]:
    paths = get_app_paths()
    indexed_names = get_indexed_document_names()
    records: list[DocumentRecord] = []

    for path in sorted(paths.documents_dir.glob("*.pdf"), key=lambda item: item.stat().st_mtime, reverse=True):
        stat = path.stat()
        records.append(
            DocumentRecord(
                name=path.name,
                size_bytes=stat.st_size,
                modified_at=friendly_datetime(_timestamp_to_iso(stat.st_mtime)),
                is_indexed=path.name in indexed_names,
            )
        )

    return records


def get_indexed_document_names() -> set[str]:
    file_list_path = get_app_paths().documents_dir / "file_list.txt"
    if not file_list_path.exists():
        return set()

    return {
        line.strip()
        for line in file_list_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    }


def has_index_artifacts() -> bool:
    paths = get_app_paths()
    return (paths.faiss_index_dir / "index.faiss").exists() and (paths.faiss_index_dir / "index.pkl").exists()


def validate_pdf_bytes(data: bytes) -> bool:
    return bool(data) and data[:4] == b"%PDF"


def sanitize_document_name(name: str) -> str:
    return Path(name).name


def read_document_bytes(name: str) -> bytes:
    path = get_app_paths().documents_dir / sanitize_document_name(name)
    return path.read_bytes()


def apply_pending_changes(
    upload_changes: list[PendingLibraryChange],
    pending_deletes: list[str],
) -> dict[str, object]:
    paths = get_app_paths()
    upload_map = {sanitize_document_name(change.name): change for change in upload_changes}
    delete_set = {sanitize_document_name(name) for name in pending_deletes}

    for name, change in upload_map.items():
        if change.conflict_state == "replace" and name in delete_set:
            delete_set.discard(name)

    report: dict[str, object] = {
        "uploaded": [],
        "replaced": [],
        "deleted": [],
        "skipped": [],
        "invalid": [],
        "error": "",
        "rolled_back": False,
    }

    for name, change in upload_map.items():
        target = paths.documents_dir / name
        if change.conflict_state == "skip":
            report["skipped"].append(name)
            continue

        if not validate_pdf_bytes(change.data or b""):
            report["invalid"].append(name)
            continue

        if target.exists() and change.conflict_state not in {"replace", "none"}:
            report["invalid"].append(name)

    if report["invalid"]:
        return report

    actual_changes = any(change.conflict_state != "skip" for change in upload_map.values()) or bool(delete_set)
    if not actual_changes:
        return report

    backup_root = Path(tempfile.mkdtemp(prefix="library_txn_", dir=paths.data_dir))
    affected_names = sorted(set(upload_map) | delete_set)
    try:
        _backup_current_state(paths, affected_names, backup_root)
        _apply_document_writes(paths, upload_map, delete_set, report)
        _rebuild_runtime_artifacts(paths)
    except Exception as exc:
        _restore_current_state(paths, affected_names, backup_root)
        report["error"] = str(exc)
        report["rolled_back"] = True
    finally:
        shutil.rmtree(backup_root, ignore_errors=True)

    return report


def library_metrics() -> dict[str, str]:
    records = list_documents()
    indexed_count = sum(1 for record in records if record.is_indexed)
    total_size = sum(record.size_bytes for record in records)
    return {
        "total_documents": str(len(records)),
        "indexed_documents": str(indexed_count),
        "total_size": humanize_bytes(total_size),
        "index_ready": "yes" if has_index_artifacts() else "no",
    }


def _backup_current_state(paths, affected_names: list[str], backup_root: Path) -> None:
    docs_backup_dir = backup_root / "documents"
    docs_backup_dir.mkdir(parents=True, exist_ok=True)

    for name in affected_names:
        source = paths.documents_dir / name
        if source.exists():
            shutil.copy2(source, docs_backup_dir / name)

    file_list_path = paths.documents_dir / "file_list.txt"
    if file_list_path.exists():
        shutil.copy2(file_list_path, backup_root / "file_list.txt")

    if paths.faiss_index_dir.exists():
        shutil.copytree(paths.faiss_index_dir, backup_root / "faiss_index")


def _apply_document_writes(paths, upload_map: dict[str, PendingLibraryChange], delete_set: set[str], report: dict[str, object]) -> None:
    paths.documents_dir.mkdir(parents=True, exist_ok=True)

    for name, change in upload_map.items():
        if change.conflict_state == "skip":
            continue

        target = paths.documents_dir / name
        existed_before = target.exists()
        target.write_bytes(change.data or b"")
        bucket = "replaced" if existed_before else "uploaded"
        report[bucket].append(name)

    for name in sorted(delete_set):
        target = paths.documents_dir / name
        if target.exists():
            _unlink_with_retry(target)
            report["deleted"].append(name)


def _rebuild_runtime_artifacts(paths) -> None:
    from web_app.services.rag_service import clear_runtime_cache
    from web_app.services.search_service import clear_document_cache

    clear_document_cache()
    clear_runtime_cache()
    gc.collect()

    current_files = sorted(path.name for path in paths.documents_dir.glob("*.pdf"))
    file_list_path = paths.documents_dir / "file_list.txt"

    if not current_files:
        _remove_dir_with_retry(paths.faiss_index_dir)
        file_list_path.write_text("", encoding="utf-8")
        clear_document_cache()
        clear_runtime_cache()
        gc.collect()
        return

    _remove_dir_with_retry(paths.faiss_index_dir)
    build_or_load_vectorstore()
    clear_document_cache()
    clear_runtime_cache()
    gc.collect()


def _restore_current_state(paths, affected_names: list[str], backup_root: Path) -> None:
    docs_backup_dir = backup_root / "documents"
    for name in affected_names:
        target = paths.documents_dir / name
        if target.exists():
            _unlink_with_retry(target)

    if docs_backup_dir.exists():
        for source in docs_backup_dir.glob("*"):
            shutil.copy2(source, paths.documents_dir / source.name)

    file_list_backup = backup_root / "file_list.txt"
    file_list_path = paths.documents_dir / "file_list.txt"
    if file_list_backup.exists():
        shutil.copy2(file_list_backup, file_list_path)
    elif file_list_path.exists():
        _unlink_with_retry(file_list_path)

    faiss_backup = backup_root / "faiss_index"
    _remove_dir_with_retry(paths.faiss_index_dir)
    if faiss_backup.exists():
        shutil.copytree(faiss_backup, paths.faiss_index_dir)

    from web_app.services.rag_service import clear_runtime_cache
    from web_app.services.search_service import clear_document_cache

    clear_document_cache()
    clear_runtime_cache()
    gc.collect()


def _remove_dir_with_retry(path: Path, attempts: int = 3) -> None:
    if not path.exists():
        return

    last_error: Exception | None = None
    for _ in range(attempts):
        try:
            shutil.rmtree(path)
            return
        except FileNotFoundError:
            return
        except Exception as exc:  # pragma: no cover - defensive branch for Windows file locks
            last_error = exc
            gc.collect()
            time.sleep(0.2)

    if last_error:
        raise last_error


def _unlink_with_retry(path: Path, attempts: int = 3) -> None:
    if not path.exists():
        return

    last_error: Exception | None = None
    for _ in range(attempts):
        try:
            path.unlink()
            return
        except FileNotFoundError:
            return
        except Exception as exc:  # pragma: no cover - defensive branch for Windows file locks
            last_error = exc
            gc.collect()
            time.sleep(0.2)

    if last_error:
        raise last_error


def _timestamp_to_iso(timestamp: float) -> str:
    from datetime import datetime

    return datetime.fromtimestamp(timestamp).isoformat()
