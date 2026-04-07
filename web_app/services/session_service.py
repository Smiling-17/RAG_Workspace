from __future__ import annotations

import json
from pathlib import Path

from core.session import init_session_file, load_session_data, session_file
from web_app.bootstrap import get_app_paths
from web_app.models import ChatTurnViewModel, SessionRecord, SourceReference
from web_app.utils import clip_text, now_iso


def create_session(display_title: str | None = None) -> str:
    session_id = _generate_session_id()
    init_session_file(session_id)

    if display_title:
        rename_session(session_id, display_title, custom=True)
    else:
        _upsert_title_metadata(session_id, f"Session {session_id}", custom=False)

    return session_id


def ensure_session(session_id: str) -> None:
    init_session_file(session_id)


def list_sessions(include_invalid: bool = True) -> list[SessionRecord]:
    paths = get_app_paths()
    title_map = _load_title_map()
    records: list[SessionRecord] = []

    for path in sorted(paths.memory_dir.glob("*.json")):
        session_id = path.stem
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            if include_invalid:
                records.append(
                    SessionRecord(
                        session_id=session_id,
                        display_title=clip_text(session_id, 40),
                        created_at="",
                        updated_at="",
                        turn_count=0,
                        last_question="",
                        is_valid=False,
                        error_message=str(exc),
                    )
                )
            continue

        turns = data.get("turns", [])
        created_at = data.get("created_at", "")
        updated_at = turns[-1].get("timestamp", created_at) if turns else created_at
        last_question = turns[-1].get("question", "").strip() if turns else ""
        display_title = _derive_title(session_id, data, title_map)

        records.append(
            SessionRecord(
                session_id=session_id,
                display_title=display_title,
                created_at=created_at,
                updated_at=updated_at,
                turn_count=len(turns),
                last_question=last_question,
            )
        )

    valid_records = sorted(
        [record for record in records if record.is_valid],
        key=lambda item: item.updated_at or item.created_at or "",
        reverse=True,
    )
    invalid_records = sorted(
        [record for record in records if not record.is_valid],
        key=lambda item: item.session_id,
    )
    return valid_records + invalid_records


def get_session_turns(session_id: str) -> list[ChatTurnViewModel]:
    data = load_session_data(session_id)
    turns: list[ChatTurnViewModel] = []

    for turn in data.get("turns", []):
        source_items = turn.get("sources", []) or []
        sources = []
        for idx, source in enumerate(source_items, start=1):
            sources.append(
                SourceReference(
                    index=int(source.get("index", idx)),
                    source=source.get("source", "unknown"),
                    page=source.get("page", "N/A"),
                    score=float(source.get("score", 0.0) or 0.0),
                    snippet=source.get("snippet", ""),
                )
            )
        turns.append(
            ChatTurnViewModel(
                question=turn.get("question", ""),
                answer=turn.get("answer", ""),
                rewritten_query=turn.get("rewritten_query", ""),
                sources=sources,
                timestamp=turn.get("timestamp", ""),
            )
        )

    return turns


def rename_session(session_id: str, display_title: str, custom: bool = True) -> None:
    _upsert_title_metadata(session_id, display_title, custom=custom)


def touch_session_title_from_question(session_id: str, question: str) -> None:
    title_map = _load_title_map()
    current = title_map.get(session_id, {})
    if current.get("is_custom"):
        current["updated_at"] = now_iso()
        title_map[session_id] = current
        _save_title_map(title_map)
        return

    title_map[session_id] = {
        "display_title": clip_text(question, 52) or session_id,
        "is_custom": False,
        "updated_at": now_iso(),
    }
    _save_title_map(title_map)


def delete_session(session_id: str) -> None:
    path = Path(session_file(session_id))
    if path.exists():
        path.unlink()

    title_map = _load_title_map()
    if session_id in title_map:
        del title_map[session_id]
        _save_title_map(title_map)


def export_session_bytes(session_id: str) -> bytes:
    path = Path(session_file(session_id))
    return path.read_bytes()


def get_session_record(session_id: str) -> SessionRecord | None:
    for record in list_sessions(include_invalid=True):
        if record.session_id == session_id:
            return record
    return None


def _derive_title(session_id: str, data: dict, title_map: dict[str, dict]) -> str:
    mapped = title_map.get(session_id, {})
    mapped_title = mapped.get("display_title", "").strip()
    if mapped_title:
        return mapped_title

    turns = data.get("turns", [])
    first_question = ""
    for turn in turns:
        candidate = (turn.get("question") or "").strip()
        if candidate:
            first_question = candidate
            break

    return clip_text(first_question or session_id, 52)


def _generate_session_id() -> str:
    base = Path(now_iso().replace(":", "").replace("-", "").replace(".", "")).name
    base_name = f"session-{base}"
    counter = 1

    while Path(session_file(base_name)).exists():
        base_name = f"session-{base}-{counter}"
        counter += 1

    return base_name


def _upsert_title_metadata(session_id: str, display_title: str, custom: bool) -> None:
    title_map = _load_title_map()
    title_map[session_id] = {
        "display_title": clip_text(display_title, 60) or session_id,
        "is_custom": custom,
        "updated_at": now_iso(),
    }
    _save_title_map(title_map)


def _load_title_map() -> dict[str, dict]:
    path = get_app_paths().session_title_map_path
    if not path.exists():
        return {}

    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def _save_title_map(title_map: dict[str, dict]) -> None:
    path = get_app_paths().session_title_map_path
    path.write_text(
        json.dumps(title_map, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
