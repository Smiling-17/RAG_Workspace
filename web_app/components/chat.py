from __future__ import annotations

from html import escape

import streamlit as st

from web_app.i18n import t
from web_app.models import ChatTurnViewModel, SourceReference


def render_chat_turn(turn: ChatTurnViewModel, language: str) -> None:
    with st.chat_message("user"):
        st.markdown(turn.question)

    with st.chat_message("assistant"):
        st.markdown(turn.answer)
        if turn.sources:
            render_source_line(turn.sources, language)


def render_source_line(sources: list[SourceReference], language: str) -> None:
    unique_sources: list[tuple[str, int]] = []
    seen = set()
    for source in sources:
        key = (source.source, source.page)
        if key in seen:
            continue
        seen.add(key)
        unique_sources.append(key)

    chips = "".join(
        (
            '<span class="source-chip">'
            f"{escape(name)} · {escape(t('preview.page', language))} {page}"
            "</span>"
        )
        for name, page in unique_sources
    )
    st.markdown(
        (
            '<div class="source-inline">'
            f"<span class='source-inline-label'>{escape(t('chat.sources', language))}</span>"
            f"{chips}"
            "</div>"
        ),
        unsafe_allow_html=True,
    )
