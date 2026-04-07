import os
from langchain_core.messages import HumanMessage

def serialize_history(chat_history, max_turns=3):
    messages = chat_history.messages[-max_turns * 2:]
    lines = []

    for msg in messages:
        role = "User" if isinstance(msg, HumanMessage) else "Assistant"
        lines.append(f"{role}: {msg.content}")

    return "\n".join(lines)

def build_context(docs, max_chars=5000):
    formatted = []
    total_len = 0

    for i, doc in enumerate(docs, start=1):
        source = os.path.basename(doc.metadata.get("source", "unknown"))
        page = doc.metadata.get("page", "N/A")
        content = doc.page_content.strip()

        chunk = (
            f"[Chunk {i} | Source: {source} | Page: {page}]\n"
            f"{content}\n\n"
        )

        if total_len + len(chunk) > max_chars:
            break

        formatted.append(chunk)
        total_len += len(chunk)

    return "".join(formatted)

def extract_sources(docs):
    seen = set()
    sources = []

    for i, doc in enumerate(docs, start=1):
        source = os.path.basename(doc.metadata.get("source", "unknown"))
        page = doc.metadata.get("page", "N/A")
        score = round(float(doc.metadata.get("rerank_score", 0.0)), 4)

        key = (source, page)
        if key in seen:
            continue
        seen.add(key)

        sources.append({
            "index": len(sources) + 1,
            "source": source,
            "page": page,
            "score": score
        })

    return sources

def render_sources_pretty(sources):
    if not sources:
        return "Nguồn: Không có."

    lines = ["Nguồn trích dẫn:"]
    for item in sources:
        lines.append(
            f"[{item['index']}] {item['source']} - trang {item['page']} "
            # f"(rerank={item['score']})"
        )
    return "\n".join(lines)