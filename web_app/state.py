from __future__ import annotations

import streamlit as st


DEFAULT_STATE = {
    "ui_language": "vi",
    "current_view": "chat",
    "current_session_id": None,
    "pending_uploads": {},
    "pending_deletes": [],
    "semantic_search_query": "",
    "semantic_search_results": [],
    "keyword_search_query": "",
    "keyword_search_document": None,
    "keyword_search_results": [],
    "app_notifications": [],
}


def ensure_state() -> None:
    for key, value in DEFAULT_STATE.items():
        if key not in st.session_state:
            st.session_state[key] = value


def queue_notification(level: str, message: str) -> None:
    st.session_state.app_notifications.append({"level": level, "message": message})


def flush_notifications() -> None:
    notifications = st.session_state.get("app_notifications", [])
    if not notifications:
        return

    for item in notifications:
        level = item.get("level", "info")
        message = item.get("message", "")
        if hasattr(st, "toast"):
            st.toast(message)
        else:
            getattr(st, level if level in {"success", "warning", "error"} else "info")(message)

    st.session_state.app_notifications = []


def set_current_view(view_name: str) -> None:
    st.session_state.current_view = view_name


def set_current_session(session_id: str) -> None:
    st.session_state.current_session_id = session_id
