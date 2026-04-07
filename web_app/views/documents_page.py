from __future__ import annotations

import importlib.util

import pandas as pd
import streamlit as st

from web_app.bootstrap import get_app_paths
from web_app.components.layout import render_empty_state, render_metric_row, render_page_intro
from web_app.i18n import t
from web_app.models import PendingLibraryChange
from web_app.services.document_service import (
    apply_pending_changes,
    has_index_artifacts,
    list_documents,
    sanitize_document_name,
)
from web_app.services.rag_service import clear_runtime_cache, runtime_snapshot, semantic_search
from web_app.services.search_service import available_document_names, clear_document_cache, keyword_search
from web_app.state import queue_notification
from web_app.utils import humanize_bytes


def render() -> None:
    language = st.session_state.ui_language
    documents = list_documents()
    staged_uploads: dict[str, PendingLibraryChange] = st.session_state.pending_uploads
    staged_deletes: list[str] = st.session_state.pending_deletes

    render_page_intro(
        t("library.title", language),
        t("library.subtitle", language),
    )
    st.caption(_library_summary(language, documents, staged_uploads, staged_deletes))

    _render_documents_panel(language, documents, staged_uploads, staged_deletes)

    with st.expander(t("library.tools_title", language), expanded=False):
        st.caption(t("library.tools_body", language))
        search_tab, runtime_tab = st.tabs(
            [
                t("library.tab_search", language),
                t("library.tab_runtime", language),
            ]
        )

        with search_tab:
            _render_search_panel(language)

        with runtime_tab:
            _render_runtime_panel(language)


def _library_summary(language: str, documents, staged_uploads: dict[str, PendingLibraryChange], staged_deletes: list[str]) -> str:
    segments = [
        f"{len(documents)} {t('sidebar.documents', language).lower()}",
        t("documents.index_ready", language) if has_index_artifacts() else t("documents.index_partial", language),
    ]
    pending_count = len(staged_uploads) + len(staged_deletes)
    if pending_count:
        segments.append(f"{pending_count} {t('library.pending_changes', language).lower()}")
    return " | ".join(segments)


def _render_documents_panel(
    language: str,
    documents,
    staged_uploads: dict[str, PendingLibraryChange],
    staged_deletes: list[str],
) -> None:
    upload_col, delete_col = st.columns(2, gap="large")

    with upload_col:
        st.markdown(f"### {t('documents.upload_title', language)}")
        st.caption(t("documents.upload_help", language))
        uploaded_files = st.file_uploader(
            t("documents.upload_title", language),
            type=["pdf"],
            accept_multiple_files=True,
            label_visibility="collapsed",
        )
        if st.button(t("documents.stage_upload", language), use_container_width=True):
            _stage_uploads(uploaded_files, language)

    with delete_col:
        st.markdown(f"### {t('documents.mark_delete', language)}")
        if documents:
            delete_selection = st.multiselect(
                t("documents.select_delete", language),
                options=[document.name for document in documents],
            )
            if st.button(t("documents.mark_delete", language), use_container_width=True):
                _stage_deletes(delete_selection)
                st.rerun()
        else:
            st.caption(t("documents.no_docs_body", language))

    _render_pending_changes(language, documents, staged_uploads, staged_deletes)

    st.markdown(f"### {t('documents.library', language)}")
    if documents:
        frame = pd.DataFrame(
            [
                {
                    "name": document.name,
                    "size": humanize_bytes(document.size_bytes),
                    "updated": document.modified_at,
                    "indexed": "yes" if document.is_indexed else "no",
                }
                for document in documents
            ]
        )
        st.dataframe(frame, use_container_width=True, hide_index=True)
    else:
        render_empty_state(
            title=t("documents.no_docs_title", language),
            body=t("documents.no_docs_body", language),
            icon="*",
        )


def _render_pending_changes(
    language: str,
    documents,
    staged_uploads: dict[str, PendingLibraryChange],
    staged_deletes: list[str],
) -> None:
    if not staged_uploads and not staged_deletes:
        return

    unresolved = any(
        any(document.name == name for document in documents) and change.conflict_state == "unresolved"
        for name, change in staged_uploads.items()
    )

    with st.expander(
        f"{t('library.pending_changes', language)} ({len(staged_uploads) + len(staged_deletes)})",
        expanded=True,
    ):
        if staged_uploads:
            st.markdown(f"**{t('documents.pending_uploads', language)}**")
            for name in sorted(staged_uploads.keys()):
                change = staged_uploads[name]
                with st.container(border=True):
                    st.markdown(f"**{name}**")
                    st.caption(humanize_bytes(change.size_bytes))
                    if any(document.name == name for document in documents):
                        selected_state = st.selectbox(
                            t("documents.conflict", language),
                            options=["unresolved", "replace", "skip"],
                            format_func=lambda key: {
                                "unresolved": t("documents.conflict_unresolved", language),
                                "replace": t("documents.conflict_replace", language),
                                "skip": t("documents.conflict_skip", language),
                            }[key],
                            index=["unresolved", "replace", "skip"].index(change.conflict_state),
                            key=f"conflict-{name}",
                        )
                        change.conflict_state = selected_state
                    if st.button(t("common.delete", language), key=f"remove-upload-{name}", use_container_width=True):
                        del staged_uploads[name]
                        st.rerun()

        if staged_deletes:
            st.markdown(f"**{t('documents.pending_deletes', language)}**")
            for name in list(staged_deletes):
                with st.container(border=True):
                    st.markdown(f"**{name}**")
                    if st.button(t("common.cancel", language), key=f"cancel-delete-{name}", use_container_width=True):
                        staged_deletes.remove(name)
                        st.rerun()

        if unresolved:
            st.warning(t("documents.conflict_unresolved_warning", language))

        apply_disabled = unresolved or (not staged_uploads and not staged_deletes)
        if st.button(t("common.apply_changes", language), use_container_width=True, disabled=apply_disabled):
            with st.spinner(t("common.loading", language)):
                report = apply_pending_changes(list(staged_uploads.values()), staged_deletes)

            if report["error"]:
                st.error(f"{t('documents.apply_error', language)} {report['error']}")
                return

            if report["invalid"]:
                invalid_names = ", ".join(report["invalid"])
                st.error(f"{t('documents.apply_error', language)} {invalid_names}")
                return

            st.session_state.pending_uploads = {}
            st.session_state.pending_deletes = []
            queue_notification("success", t("documents.apply_success", language))
            st.rerun()


def _render_search_panel(language: str) -> None:
    semantic_tab, keyword_tab = st.tabs(
        [t("search.semantic_tab", language), t("search.keyword_tab", language)]
    )

    with semantic_tab:
        with st.form("semantic-search-form"):
            query = st.text_input(
                t("search.query", language),
                value=st.session_state.semantic_search_query,
            )
            top_k = st.slider(t("search.top_k", language), min_value=3, max_value=8, value=5)
            submitted = st.form_submit_button(t("common.search", language))
        if submitted:
            st.session_state.semantic_search_query = query
            st.session_state.semantic_search_results = semantic_search(query, top_k=top_k) if query.strip() else []

        _render_search_results(
            st.session_state.semantic_search_results,
            language,
            has_query=bool(st.session_state.semantic_search_query.strip()),
        )

    with keyword_tab:
        document_names = available_document_names()
        with st.form("keyword-search-form"):
            if document_names:
                document = st.selectbox(
                    t("search.document", language),
                    options=document_names,
                    index=document_names.index(st.session_state.keyword_search_document)
                    if st.session_state.keyword_search_document in document_names
                    else 0,
                )
            else:
                document = None
                st.caption(t("documents.no_docs_body", language))
            query = st.text_input(
                t("search.query", language),
                value=st.session_state.keyword_search_query,
            )
            submitted = st.form_submit_button(t("common.search", language), disabled=not document_names)
        if submitted:
            st.session_state.keyword_search_document = document
            st.session_state.keyword_search_query = query
            st.session_state.keyword_search_results = keyword_search(document, query) if query.strip() else []

        _render_search_results(
            st.session_state.keyword_search_results,
            language,
            has_query=bool(st.session_state.keyword_search_query.strip()),
        )


def _render_search_results(results, language: str, has_query: bool) -> None:
    if not has_query:
        render_empty_state(
            title=t("search.idle_title", language),
            body=t("search.idle_body", language),
            icon="?",
        )
        return

    if not results:
        render_empty_state(
            title=t("search.no_results", language),
            body=t("search.empty_body", language),
            icon="?",
        )
        return

    for result in results:
        with st.container(border=True):
            st.markdown(f"**{result.document} | {t('preview.page', language)} {result.page}**")
            if result.snippet:
                st.caption(result.snippet)


def _render_runtime_panel(language: str) -> None:
    action_columns = st.columns([1, 1, 1], gap="small")
    snapshot = None

    with action_columns[0]:
        if st.button(t("settings.verify", language), use_container_width=True, key="runtime-verify"):
            try:
                snapshot = runtime_snapshot()
            except Exception as exc:
                st.error(str(exc))
    with action_columns[1]:
        if st.button(t("settings.clear_runtime", language), use_container_width=True, key="runtime-clear-runtime"):
            clear_runtime_cache()
            queue_notification("success", t("notifications.runtime_cleared", language))
            st.rerun()
    with action_columns[2]:
        if st.button(t("settings.clear_search", language), use_container_width=True, key="runtime-clear-search"):
            clear_document_cache()
            queue_notification("success", t("notifications.search_cleared", language))
            st.rerun()

    if snapshot is not None:
        render_metric_row(
            [
                (t("chat.active_model", language), snapshot.model_name, ""),
                ("Reranker", snapshot.reranker_name, ""),
                ("Device", snapshot.device, ""),
                (
                    t("common.status", language),
                    t("documents.index_ready", language)
                    if snapshot.index_ready
                    else t("documents.index_partial", language),
                    "",
                ),
            ]
        )

    with st.expander(t("library.advanced", language), expanded=False):
        st.markdown(f"### {t('settings.command', language)}")
        st.code("streamlit run web_app/app.py", language="bash")

        st.markdown(f"### {t('settings.optional_components', language)}")
        st.json(
            {
                "streamlit": importlib.util.find_spec("streamlit") is not None,
                "pypdf": importlib.util.find_spec("pypdf") is not None,
            }
        )

        st.markdown(f"### {t('settings.paths', language)}")
        paths = get_app_paths()
        st.json(
            {
                "project_root": str(paths.project_root),
                "documents_dir": str(paths.documents_dir),
                "memory_dir": str(paths.memory_dir),
                "faiss_index_dir": str(paths.faiss_index_dir),
                "web_app_dir": str(paths.web_app_dir),
                "metadata_store": str(paths.session_title_map_path),
            }
        )


def _stage_uploads(uploaded_files, language: str) -> None:
    if not uploaded_files:
        return

    documents = {document.name for document in list_documents()}
    staged_uploads: dict[str, PendingLibraryChange] = st.session_state.pending_uploads
    for file in uploaded_files:
        safe_name = sanitize_document_name(file.name)
        conflict_state = "unresolved" if safe_name in documents else "none"
        staged_uploads[safe_name] = PendingLibraryChange(
            kind="upload",
            name=safe_name,
            data=file.getvalue(),
            size_bytes=file.size,
            conflict_state=conflict_state,
        )
    queue_notification("success", t("common.pending", language))
    st.rerun()


def _stage_deletes(delete_selection: list[str]) -> None:
    staged_deletes: list[str] = st.session_state.pending_deletes
    for name in delete_selection:
        if name not in staged_deletes:
            staged_deletes.append(name)
