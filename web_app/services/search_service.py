from __future__ import annotations

import streamlit as st
from pypdf import PdfReader

from web_app.bootstrap import get_app_paths
from web_app.models import SearchHit
from web_app.utils import clip_text, normalize_whitespace


@st.cache_data(show_spinner=False)
def get_document_pages(document_name: str, modified_at: float) -> list[str]:
    del modified_at
    path = get_app_paths().documents_dir / document_name
    reader = PdfReader(str(path))
    pages: list[str] = []

    for page in reader.pages:
        extracted = page.extract_text() or ""
        pages.append(normalize_whitespace(extracted))

    return pages


def clear_document_cache() -> None:
    get_document_pages.clear()


def keyword_search(document_name: str, query: str, limit: int = 12) -> list[SearchHit]:
    query = normalize_whitespace(query)
    if not document_name or not query:
        return []

    path = get_app_paths().documents_dir / document_name
    if not path.exists():
        return []

    pages = get_document_pages(document_name, path.stat().st_mtime)
    lowered_query = query.lower()
    results: list[SearchHit] = []

    for page_number, text in enumerate(pages, start=1):
        lowered_text = text.lower()
        start = lowered_text.find(lowered_query)
        if start < 0:
            continue

        results.append(
            SearchHit(
                document=document_name,
                page=page_number,
                score=1.0,
                snippet=_make_snippet(text, start, len(query)),
                origin="keyword",
            )
        )

        if len(results) >= limit:
            break

    return results


def available_document_names() -> list[str]:
    return sorted([path.name for path in get_app_paths().documents_dir.glob("*.pdf")])


def _make_snippet(text: str, start: int, width: int) -> str:
    snippet_start = max(0, start - 120)
    snippet_end = min(len(text), start + width + 120)
    snippet = text[snippet_start:snippet_end]
    return clip_text(snippet, 260)
