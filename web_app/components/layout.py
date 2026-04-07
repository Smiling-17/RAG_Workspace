from __future__ import annotations

import base64
from functools import lru_cache

import streamlit as st

from web_app.bootstrap import get_app_paths
from web_app.i18n import LANGUAGE_OPTIONS, t
from web_app.state import queue_notification, set_current_session, set_current_view
from web_app.utils import clip_text


def inject_global_styles(view_mode: str = "workspace") -> None:
    css_path = get_app_paths().assets_dir / "styles.css"
    if css_path.exists():
        st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

    max_width = "980px" if view_mode == "chat" else "1120px"
    st.markdown(
        f"""
        <style>
        .block-container {{
            max-width: {max_width};
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_page_intro(title: str, subtitle: str, badges: list[str] | None = None) -> None:
    del badges
    st.markdown(
        (
            '<section class="page-intro">'
            f"<h1>{title}</h1>"
            f"<p class='page-subtitle'>{subtitle}</p>"
            "</section>"
        ),
        unsafe_allow_html=True,
    )


def render_chat_header(title: str) -> None:
    st.markdown(
        (
            '<section class="chat-shell-header">'
            f"<h1>{title}</h1>"
            "</section>"
        ),
        unsafe_allow_html=True,
    )


def render_metric_row(metrics: list[tuple[str, str, str]]) -> None:
    if not metrics:
        return

    columns = st.columns(len(metrics), gap="small")
    for column, (label, value, hint) in zip(columns, metrics):
        with column:
            hint_block = f"<span class='metric-hint'>{hint}</span>" if hint else ""
            st.markdown(
                (
                    '<div class="metric-card">'
                    f"<span class='metric-label'>{label}</span>"
                    f"<strong class='metric-value'>{value}</strong>"
                    f"{hint_block}"
                    "</div>"
                ),
                unsafe_allow_html=True,
            )


def render_empty_state(title: str, body: str, icon: str = "*") -> None:
    st.markdown(
        (
            '<div class="empty-state">'
            f"<div class='empty-icon'>{icon}</div>"
            f"<h3>{title}</h3>"
            f"<p>{body}</p>"
            "</div>"
        ),
        unsafe_allow_html=True,
    )


def render_sidebar(language: str, current_view: str, sessions: list) -> None:
    with st.sidebar:
        st.markdown(_render_brand_lockup(), unsafe_allow_html=True)

        if st.button(t("chat.new_session", language), key="sidebar-new-chat", use_container_width=True, type="primary"):
            from web_app.services.session_service import create_session

            session_id = create_session()
            set_current_session(session_id)
            set_current_view("chat")
            queue_notification("success", t("notifications.session_created", language))
            st.rerun()

        _render_nav_button("chat", t("nav.chat", language), current_view)
        _render_nav_button("library", t("nav.library", language), current_view)

        if sessions:
            st.markdown(
                f"<div class='sidebar-group-label'>{t('sidebar.recent_chats', language)}</div>",
                unsafe_allow_html=True,
            )
            for record in sessions[:5]:
                active = record.session_id == st.session_state.current_session_id and current_view == "chat"
                if st.button(
                    clip_text(record.display_title or record.session_id, 26),
                    key=f"recent-session-{record.session_id}",
                    use_container_width=True,
                    type="secondary" if active else "tertiary",
                ):
                    set_current_session(record.session_id)
                    set_current_view("chat")
                    st.rerun()

        st.divider()
        st.caption(t("sidebar.language_compact", language))
        st.selectbox(
            t("sidebar.language", language),
            options=list(LANGUAGE_OPTIONS.keys()),
            format_func=lambda code: LANGUAGE_OPTIONS[code],
            key="ui_language",
            label_visibility="collapsed",
        )


def _render_nav_button(view_name: str, label: str, current_view: str) -> None:
    button_type = "secondary" if current_view == view_name else "tertiary"
    if st.button(label, key=f"nav-{view_name}", use_container_width=True, type=button_type):
        set_current_view(view_name)
        st.rerun()


def _render_brand_lockup() -> str:
    logo_data_uri = _load_logo_data_uri()
    logo_html = (
        f"<img src='{logo_data_uri}' alt='Logo' class='sidebar-brand-logo' />"
        if logo_data_uri
        else "<div class='sidebar-brand-fallback'>R</div>"
    )
    return (
        '<div class="sidebar-brand-shell">'
        f"{logo_html}"
        '<div class="sidebar-brand-copy">'
        '<div class="sidebar-brand-title">RAG Workspace</div>'
        "</div>"
        "</div>"
    )


@lru_cache(maxsize=1)
def _load_logo_data_uri() -> str:
    logo_path = get_app_paths().project_root / "configs" / "logo.png"
    if not logo_path.exists():
        return ""

    encoded = base64.b64encode(logo_path.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{encoded}"
