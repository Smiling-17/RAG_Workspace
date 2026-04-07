
def rerank_docs(query, docs, reranker, top_k=5):
    if not docs:
        return []

    pairs = [(query, doc.page_content[:1200]) for doc in docs]
    scores = reranker.predict(pairs)

    ranked = sorted(
        zip(docs, scores),
        key=lambda x: x[1],
        reverse=True
    )

    results = []
    for doc, score in ranked[:top_k]:
        doc.metadata["rerank_score"] = float(score)
        results.append(doc)

    return results