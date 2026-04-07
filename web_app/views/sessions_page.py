from __future__ import annotations

import pandas as pd
import streamlit as st

from web_app.components.layout import render_empty_state, render_metric_row, render_page_intro
from web_app.i18n import t
from web_app.services.session_service import (
    delete_session,
    export_session_bytes,
    get_session_turns,
    list_sessions,
    rename_session,
)
from web_app.state import queue_notification, set_current_session
from web_app.utils import friendly_datetime


def render() -> None:
    language = st.session_state.ui_language
    sessions = list_sessions(include_invalid=True)

    render_page_intro(
        t("sessions.title", language),
        t("sessions.subtitle", language),
        badges=["Memory", "Export"],
    )
    render_metric_row(
        [
            (t("sidebar.sessions", language), str(len(sessions)), ""),
            (
                t("sessions.corrupted", language),
                str(sum(1 for session in sessions if not session.is_valid)),
                "",
            ),
        ]
    )

    if not sessions:
        render_empty_state(
            title=t("sessions.empty_title", language),
            body=t("sessions.empty_body", language),
            icon="◎",
        )
        return

    search_term = st.text_input(t("sessions.search", language))
    filtered = [
        session
        for session in sessions
        if search_term.lower() in session.display_title.lower() or search_term.lower() in session.session_id.lower()
    ]

    if not filtered:
        render_empty_state(
            title=t("search.no_results", language),
            body=t("sessions.empty_body", language),
            icon="⌕",
        )
        return

    list_column, detail_column = st.columns([1.1, 1.4], gap="large")
    with list_column:
        frame = pd.DataFrame(
            [
                {
                    "title": session.display_title,
                    "session_id": session.session_id,
                    "turns": session.turn_count,
                    "updated": friendly_datetime(session.updated_at or session.created_at),
                    "valid": "yes" if session.is_valid else "no",
                }
                for session in filtered
            ]
        )
        st.dataframe(frame, use_container_width=True, hide_index=True)
        selected_session_id = st.selectbox(
            t("chat.select_session", language),
            options=[session.session_id for session in filtered],
            format_func=lambda sid: next(
                (
                    f"{session.display_title} ({session.session_id})"
                    for session in filtered
                    if session.session_id == sid
                ),
                sid,
            ),
        )

    selected = next(session for session in filtered if session.session_id == selected_session_id)
    turns = get_session_turns(selected_session_id) if selected.is_valid else []

    with detail_column:
        st.markdown(f"### {selected.display_title}")
        st.caption(selected.session_id)
        st.metric(t("common.turns", language), selected.turn_count)
        st.caption(f"{t('common.last_updated', language)}: {friendly_datetime(selected.updated_at or selected.created_at)}")

        if st.button(t("sessions.load_chat", language), use_container_width=True):
            set_current_session(selected_session_id)
            queue_notification("success", t("notifications.session_loaded", language))
            st.rerun()

        title_value = st.text_input(
            t("sessions.title_input", language),
            value=selected.display_title,
        )
        if st.button(t("sessions.rename", language), use_container_width=True):
            rename_session(selected_session_id, title_value, custom=True)
            queue_notification("success", t("notifications.session_renamed", language))
            st.rerun()

        st.download_button(
            label=t("common.export", language),
            data=export_session_bytes(selected_session_id),
            file_name=f"{selected_session_id}.json",
            mime="application/json",
            use_container_width=True,
        )

        with st.expander(t("sessions.danger", language)):
            st.warning(t("sessions.delete_confirm", language))
            if st.button(t("common.delete", language), key=f"delete-session-{selected_session_id}", use_container_width=True):
                delete_session(selected_session_id)
                if st.session_state.current_session_id == selected_session_id:
                    st.session_state.current_session_id = None
                queue_notification("success", t("notifications.session_deleted", language))
                st.rerun()

        if not selected.is_valid:
            st.error(selected.error_message or t("sessions.corrupted", language))
            return

        st.markdown("### Transcript")
        if not turns:
            render_empty_state(
                title=t("chat.empty_title", language),
                body=t("chat.empty_body", language),
                icon="✦",
            )
        else:
            for turn in turns[-5:]:
                with st.container(border=True):
                    st.markdown(f"**You**: {turn.question}")
                    st.markdown(f"**Assistant**: {turn.answer}")
