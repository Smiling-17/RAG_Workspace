from __future__ import annotations

import ast
import os
from collections.abc import Callable, Iterable

import streamlit as st
import torch
import yaml
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_ollama import ChatOllama
from sentence_transformers import CrossEncoder

from core.rerank import rerank_docs
from core.session import append_turn_to_session, load_chat_history_from_file
from core.utils import build_context, serialize_history
from core.vector_store import build_or_load_vectorstore
from web_app.bootstrap import get_app_paths
from web_app.models import PreparedChatTurn, RAGRuntime, RuntimeSnapshot, SearchHit, SourceReference
from web_app.utils import clip_text, normalize_whitespace

DEFAULT_ANSWER = "I don't know based on the provided documents."
MODEL_NAME = "qwen2.5:3b"
RERANKER_NAME = "BAAI/bge-reranker-v2-m3"


@st.cache_resource(show_spinner="Warming up the local RAG runtime...")
def get_runtime() -> RAGRuntime:
    if not _has_documents():
        raise RuntimeError("No PDF documents are available. Add at least one document from the Library page.")

    with open(get_app_paths().config_path, encoding="utf-8") as handle:
        config = yaml.safe_load(handle)

    vector_store = build_or_load_vectorstore()
    retriever = vector_store.as_retriever(
        search_type="similarity_score_threshold",
        search_kwargs={"k": 8, "score_threshold": 0.2},
    )

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    reranker = CrossEncoder(RERANKER_NAME, device=device)
    llm = ChatOllama(model=MODEL_NAME, temperature=0)

    rewrite_prompt = ChatPromptTemplate.from_messages(
        [
            _parse_message_spec(config.get("rewrite_template"), default_role="system"),
            (
                "human",
                "Conversation history:\n{history}\n\n"
                "Latest user question:\n{question}\n\n"
                "Standalone query:",
            ),
        ]
    )

    answer_prompt = ChatPromptTemplate.from_messages(
        [
            _parse_message_spec(config.get("answer_template"), default_role="system"),
            MessagesPlaceholder(variable_name="chat_history"),
            (
                "human",
                "Context:\n{context}\n\nQuestion:\n{question}\n\nAnswer:",
            ),
        ]
    )

    rewrite_chain = rewrite_prompt | llm | StrOutputParser()
    answer_chain = answer_prompt | llm | StrOutputParser()

    return RAGRuntime(
        vector_store=vector_store,
        retriever=retriever,
        reranker=reranker,
        llm=llm,
        rewrite_chain=rewrite_chain,
        answer_chain=answer_chain,
        model_name=MODEL_NAME,
        reranker_name=RERANKER_NAME,
        device=str(device),
    )


def clear_runtime_cache() -> None:
    get_runtime.clear()


def prepare_chat_turn(
    session_id: str,
    question: str,
    status_callback: Callable[[str], None] | None = None,
) -> PreparedChatTurn:
    if not _has_documents():
        raise RuntimeError("No PDF documents are available. Add at least one document from the Library page.")

    runtime = get_runtime()
    history = load_chat_history_from_file(session_id)
    question = question.strip()

    _notify(status_callback, "status.rewriting")
    history_text = serialize_history(history)
    rewritten_query = question
    if history_text.strip():
        candidate = runtime.rewrite_chain.invoke({"history": history_text, "question": question}).strip()
        rewritten_query = candidate or question

    _notify(status_callback, "status.retrieving")
    docs = runtime.retriever.invoke(rewritten_query)

    _notify(status_callback, "status.reranking")
    docs = rerank_docs(rewritten_query, docs, runtime.reranker, top_k=3)
    sources = build_source_references(docs)

    if not docs:
        _notify(status_callback, "status.answering")
        stream_factory = lambda: _stream_text(DEFAULT_ANSWER)
        debug_context = ""
    else:
        context = build_context(docs)
        debug_context = context
        _notify(status_callback, "status.answering")
        stream_factory = lambda: runtime.answer_chain.stream(
            {
                "context": context,
                "question": question,
                "chat_history": history.messages,
            }
        )

    def persist(answer: str) -> None:
        append_turn_to_session(
            session_id=session_id,
            question=question,
            rewritten_query=rewritten_query,
            answer=answer,
            sources=[source.as_dict() for source in sources],
        )

        from web_app.services.session_service import touch_session_title_from_question

        touch_session_title_from_question(session_id, question)

    return PreparedChatTurn(
        session_id=session_id,
        question=question,
        rewritten_query=rewritten_query,
        sources=sources,
        stream_factory=stream_factory,
        persist_callback=persist,
        debug_context=debug_context,
    )


def semantic_search(query: str, top_k: int = 5) -> list[SearchHit]:
    if not _has_documents():
        return []

    runtime = get_runtime()
    query = query.strip()
    if not query:
        return []

    docs = runtime.retriever.invoke(query)
    docs = rerank_docs(query, docs, runtime.reranker, top_k=top_k)

    hits: list[SearchHit] = []
    for doc in docs:
        hits.append(
            SearchHit(
                document=os.path.basename(doc.metadata.get("source", "unknown")),
                page=doc.metadata.get("page", "N/A"),
                score=round(float(doc.metadata.get("rerank_score", 0.0)), 4),
                snippet=clip_text(normalize_whitespace(doc.page_content), 280),
                origin="semantic",
            )
        )

    return hits


def build_source_references(docs: list) -> list[SourceReference]:
    seen: set[tuple[str, int | str]] = set()
    sources: list[SourceReference] = []

    for doc in docs:
        source = os.path.basename(doc.metadata.get("source", "unknown"))
        page = doc.metadata.get("page", "N/A")
        key = (source, page)
        if key in seen:
            continue
        seen.add(key)

        sources.append(
            SourceReference(
                index=len(sources) + 1,
                source=source,
                page=page,
                score=round(float(doc.metadata.get("rerank_score", 0.0)), 4),
                snippet=clip_text(normalize_whitespace(doc.page_content), 260),
            )
        )

    return sources


def runtime_snapshot() -> RuntimeSnapshot:
    docs = list(get_app_paths().documents_dir.glob("*.pdf"))
    index_ready = (get_app_paths().faiss_index_dir / "index.faiss").exists()
    if not docs:
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        return RuntimeSnapshot(
            model_name=MODEL_NAME,
            reranker_name=RERANKER_NAME,
            device=str(device),
            document_count=0,
            index_ready=False,
        )

    runtime = get_runtime()
    return RuntimeSnapshot(
        model_name=runtime.model_name,
        reranker_name=runtime.reranker_name,
        device=runtime.device,
        document_count=len(docs),
        index_ready=index_ready,
    )


def _parse_message_spec(raw_value: object, default_role: str) -> tuple[str, str]:
    if isinstance(raw_value, (list, tuple)) and len(raw_value) == 2:
        return str(raw_value[0]), str(raw_value[1])

    raw_text = str(raw_value or "").strip()
    if raw_text.startswith("(") and raw_text.endswith(")"):
        try:
            parsed = ast.literal_eval(raw_text)
        except (SyntaxError, ValueError):
            parsed = None
        if isinstance(parsed, tuple) and len(parsed) == 2:
            return str(parsed[0]), str(parsed[1])

    return default_role, raw_text


def _stream_text(text: str) -> Iterable[str]:
    for token in text.split():
        yield token + " "


def _notify(callback: Callable[[str], None] | None, key: str) -> None:
    if callback:
        callback(key)


def _has_documents() -> bool:
    return any(get_app_paths().documents_dir.glob("*.pdf"))
