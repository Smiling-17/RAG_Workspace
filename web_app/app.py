from __future__ import annotations

import sys
from pathlib import Path

CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from web_app.bootstrap import bootstrap_environment

bootstrap_environment()

import streamlit as st

from web_app.components.layout import inject_global_styles, render_sidebar
from web_app.services.session_service import create_session, list_sessions
from web_app.state import ensure_state, flush_notifications, set_current_session, set_current_view
from web_app.views import chat_page, documents_page


PAGE_RENDERERS = {
    "chat": chat_page.render,
    "library": documents_page.render,
}


def main() -> None:
    st.set_page_config(
        page_title="RAG Workspace",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    ensure_state()
    sessions = _ensure_current_session()
    current_view = st.session_state.current_view
    legacy_view_map = {
        "documents": "library",
        "search": "library",
        "settings": "library",
        "sessions": "chat",
    }
    if current_view in legacy_view_map:
        current_view = legacy_view_map[current_view]
        set_current_view(current_view)
    if current_view not in PAGE_RENDERERS:
        set_current_view("chat")
        current_view = "chat"

    inject_global_styles(view_mode=current_view)

    render_sidebar(
        language=st.session_state.ui_language,
        current_view=current_view,
        sessions=sessions,
    )
    flush_notifications()

    PAGE_RENDERERS[current_view]()


def _ensure_current_session():
    sessions = [session for session in list_sessions(include_invalid=False) if session.is_valid]
    if not sessions:
        session_id = create_session()
        set_current_session(session_id)
        sessions = [session for session in list_sessions(include_invalid=False) if session.is_valid]

    valid_ids = {session.session_id for session in sessions}
    if st.session_state.current_session_id not in valid_ids:
        set_current_session(sessions[0].session_id)

    return sessions


main()
