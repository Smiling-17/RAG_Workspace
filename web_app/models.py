from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class AppPaths:
    project_root: Path
    web_app_dir: Path
    assets_dir: Path
    data_dir: Path
    streamlit_dir: Path
    documents_dir: Path
    memory_dir: Path
    faiss_index_dir: Path
    config_path: Path
    session_title_map_path: Path


@dataclass
class SourceReference:
    index: int
    source: str
    page: int | str
    score: float
    snippet: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "index": self.index,
            "source": self.source,
            "page": self.page,
            "score": self.score,
            "snippet": self.snippet,
        }


@dataclass
class ChatTurnViewModel:
    question: str
    answer: str
    rewritten_query: str
    sources: list[SourceReference] = field(default_factory=list)
    timestamp: str = ""


@dataclass
class SessionRecord:
    session_id: str
    display_title: str
    created_at: str
    updated_at: str
    turn_count: int
    last_question: str
    is_valid: bool = True
    error_message: str = ""


@dataclass
class DocumentRecord:
    name: str
    size_bytes: int
    modified_at: str
    is_indexed: bool
    pending_action: str = ""
    conflict_state: str = "none"


@dataclass
class PendingLibraryChange:
    kind: str
    name: str
    data: bytes | None = None
    size_bytes: int = 0
    conflict_state: str = "none"


@dataclass
class SearchHit:
    document: str
    page: int | str
    score: float
    snippet: str
    origin: str


@dataclass
class RuntimeSnapshot:
    model_name: str
    reranker_name: str
    device: str
    document_count: int
    index_ready: bool


@dataclass
class RAGRuntime:
    vector_store: Any
    retriever: Any
    reranker: Any
    llm: Any
    rewrite_chain: Any
    answer_chain: Any
    model_name: str
    reranker_name: str
    device: str


@dataclass
class PreparedChatTurn:
    session_id: str
    question: str
    rewritten_query: str
    sources: list[SourceReference]
    stream_factory: Callable[[], Iterable[str]]
    persist_callback: Callable[[str], None]
    debug_context: str = ""
