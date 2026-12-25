"""Chunk local HR/IT policy files and index them in Qdrant using Jina cloud embeddings."""
from __future__ import annotations

import hashlib
from pathlib import Path
from qdrant_client import models

from backend import config
from backend.rag.embeddings import embed_texts
from backend.rag.chunking import chunk_markdown
from backend.rag.qdrant_store import recreate_collection, upsert_points


def ingest_policies() -> int:
    files = sorted(config.POLICY_DIR.glob("*.md"))
    if not files:
        raise RuntimeError(f"No Markdown policy documents found in {config.POLICY_DIR}")
    chunks: list[dict] = []
    for file_path in files:
        chunks.extend(chunk_markdown(file_path.read_text(encoding="utf-8"), file_path.name))
    vectors: list[list[float]] = []
    batch_size = 32
    for offset in range(0, len(chunks), batch_size):
        vectors.extend(embed_texts([item["text"] for item in chunks[offset:offset + batch_size]]))
    if not vectors:
        raise RuntimeError("No policy text was extracted for indexing.")
    recreate_collection(len(vectors[0]))
    points = []
    for item, vector in zip(chunks, vectors):
        stable_id = hashlib.sha256((item["source"] + item["section"] + item["text"]).encode()).hexdigest()
        point_id = str(__import__("uuid").UUID(stable_id[:32]))
        points.append(models.PointStruct(
            id=point_id,
            vector=vector,
            payload={**item, "citation": f"{item['source']} — {item['section']}"},
        ))
    upsert_points(points)
    return len(points)


if __name__ == "__main__":
    count = ingest_policies()
    print(f"Indexed {count} policy chunks into Qdrant collection '{config.QDRANT_COLLECTION}'.")
