from __future__ import annotations

import streamlit as st

from web_app.components.chat import render_chat_turn, render_source_line
from web_app.components.layout import render_chat_header, render_empty_state
from web_app.i18n import t
from web_app.models import PreparedChatTurn
from web_app.services.document_service import list_documents
from web_app.services.rag_service import clear_runtime_cache, prepare_chat_turn
from web_app.services.session_service import (
    create_session,
    delete_session,
    export_session_bytes,
    get_session_record,
    get_session_turns,
    list_sessions,
    rename_session,
)
from web_app.state import queue_notification, set_current_session


def render() -> None:
    language = st.session_state.ui_language
    current_session_id = st.session_state.current_session_id
    record = get_session_record(current_session_id)
    turns = get_session_turns(current_session_id)
    has_documents = bool(list_documents())

    header_col, menu_col = st.columns([12, 1], gap="small")
    with header_col:
        render_chat_header(record.display_title if record else t("chat.title", language))
    with menu_col:
        _render_session_menu(record, language)

    if not turns:
        render_empty_state(
            title=t("chat.empty_title", language),
            body=t("chat.empty_body", language) if has_documents else t("documents.no_docs_body", language),
            icon="*",
        )
    else:
        for turn in turns:
            render_chat_turn(turn, language)

    prompt = st.chat_input(t("chat.ask_placeholder", language), disabled=not has_documents)
    if prompt:
        _handle_prompt(prompt, language)


def _render_session_menu(record, language: str) -> None:
    if not record:
        return

    if hasattr(st, "popover"):
        container = st.popover("...", help=t("chat.session_menu", language))
    else:
        container = st.expander(t("chat.session_menu", language), expanded=False)

    with container:
        title_value = st.text_input(
            t("sessions.title_input", language),
            value=record.display_title,
            key=f"session-title-{record.session_id}",
        )
        if st.button(t("sessions.rename", language), use_container_width=True, key=f"rename-{record.session_id}"):
            rename_session(record.session_id, title_value, custom=True)
            queue_notification("success", t("notifications.session_renamed", language))
            st.rerun()

        st.download_button(
            label=t("common.export", language),
            data=export_session_bytes(record.session_id),
            file_name=f"{record.session_id}.json",
            mime="application/json",
            use_container_width=True,
            key=f"export-{record.session_id}",
        )

        if st.button(t("chat.refresh_engine", language), use_container_width=True, key=f"refresh-{record.session_id}"):
            clear_runtime_cache()
            queue_notification("success", t("notifications.runtime_cleared", language))
            st.rerun()

        st.divider()
        if st.button(t("common.delete", language), use_container_width=True, key=f"delete-{record.session_id}"):
            delete_session(record.session_id)
            remaining = [session for session in list_sessions(include_invalid=False) if session.is_valid]
            next_session_id = remaining[0].session_id if remaining else create_session()
            set_current_session(next_session_id)
            queue_notification("success", t("notifications.session_deleted", language))
            st.rerun()


def _handle_prompt(prompt: str, language: str) -> None:
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        status = st.status(t("status.rewriting", language), expanded=False)
        try:
            prepared = prepare_chat_turn(
                st.session_state.current_session_id,
                prompt,
                status_callback=lambda key: status.update(label=t(key, language), state="running"),
            )
            answer = _write_stream(prepared)
            status.update(label=t("status.complete", language), state="complete")
            if prepared.sources:
                render_source_line(prepared.sources, language)
            prepared.persist_callback(answer.strip())
            st.rerun()
        except Exception:
            status.update(label=t("status.failed", language), state="error")
            st.error(t("chat.error", language))


def _write_stream(prepared: PreparedChatTurn) -> str:
    if hasattr(st, "write_stream"):
        return st.write_stream(prepared.stream_factory())

    chunks = []
    placeholder = st.empty()
    for chunk in prepared.stream_factory():
        chunks.append(str(chunk))
        placeholder.markdown("".join(chunks))
    return "".join(chunks)
