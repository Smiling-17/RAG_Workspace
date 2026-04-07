from __future__ import annotations

import importlib.util

import streamlit as st

from web_app.bootstrap import get_app_paths
from web_app.components.layout import render_metric_row, render_page_intro
from web_app.i18n import t
from web_app.services.document_service import list_documents
from web_app.services.rag_service import clear_runtime_cache, runtime_snapshot
from web_app.services.search_service import clear_document_cache
from web_app.services.session_service import list_sessions
from web_app.state import queue_notification


def render() -> None:
    language = st.session_state.ui_language
    render_page_intro(
        t("settings.title", language),
        t("settings.subtitle", language),
        badges=["Runtime", "Paths"],
    )
    render_metric_row(
        [
            (t("sidebar.documents", language), str(len(list_documents())), ""),
            (t("sidebar.sessions", language), str(len(list_sessions(include_invalid=True))), ""),
        ]
    )

    st.markdown(f"### {t('settings.command', language)}")
    st.code("streamlit run web_app/app.py", language="bash")

    runtime_col, path_col = st.columns([1.1, 1], gap="large")
    with runtime_col:
        st.markdown(f"### {t('settings.runtime', language)}")
        if st.button(t("settings.verify", language), use_container_width=True):
            try:
                snapshot = runtime_snapshot()
            except Exception as exc:
                st.error(str(exc))
            else:
                st.success(t("settings.ready", language))
                st.json(
                    {
                        "model": snapshot.model_name,
                        "reranker": snapshot.reranker_name,
                        "device": snapshot.device,
                        "document_count": snapshot.document_count,
                        "index_ready": snapshot.index_ready,
                    }
                )

        if st.button(t("settings.clear_runtime", language), use_container_width=True):
            clear_runtime_cache()
            queue_notification("success", t("notifications.runtime_cleared", language))
            st.rerun()

        if st.button(t("settings.clear_search", language), use_container_width=True):
            clear_document_cache()
            queue_notification("success", t("notifications.search_cleared", language))
            st.rerun()

        st.markdown(f"### {t('settings.optional_components', language)}")
        components = {
            "streamlit": importlib.util.find_spec("streamlit") is not None,
            "pypdf": importlib.util.find_spec("pypdf") is not None,
        }
        st.json(components)

    with path_col:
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
