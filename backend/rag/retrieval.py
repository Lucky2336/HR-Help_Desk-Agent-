"""Retrieve source-labelled policy snippets from Qdrant Cloud."""
from backend import config
from backend.rag.embeddings import embed_texts
from backend.rag.qdrant_store import search


def retrieve_policy(question: str) -> tuple[str, list[dict]]:
    query_vector = embed_texts([question], task="retrieval.query")[0]
    hits = search(query_vector)
    accepted = [hit for hit in hits if float(hit.score or 0) >= config.QDRANT_MIN_SCORE]
    sources: list[dict] = []
    context_blocks: list[str] = []
    seen: set[str] = set()
    for index, hit in enumerate(accepted, start=1):
        payload = hit.payload or {}
        citation = str(payload.get("citation", payload.get("source", "Policy document")))
        if citation not in seen:
            sources.append({"id": index, "citation": citation, "source": payload.get("source", "")})
            seen.add(citation)
        context_blocks.append(f"[SOURCE: {citation}]\n{payload.get('text', '')}")
    return "\n\n---\n\n".join(context_blocks), sources
