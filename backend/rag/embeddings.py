"""Cloud embeddings using Jina AI"""
from __future__ import annotations

import requests
from backend import config


def embed_texts(texts: list[str], task: str = "retrieval.passage") -> list[list[float]]:
    if not config.JINA_API_KEY:
        raise RuntimeError("JINA_API_KEY is not configured.")
    if not texts:
        return []
    response = requests.post(
        config.JINA_EMBEDDING_URL,
        headers={"Authorization": f"Bearer {config.JINA_API_KEY}", "Content-Type": "application/json"},
        json={"model": config.JINA_EMBEDDING_MODEL, "task": task, "input": texts, "embedding_type": "float", "normalized": True},
        timeout=60,
    )
    response.raise_for_status()
    body = response.json()
    rows = sorted(body["data"], key=lambda item: item.get("index", 0))
    vectors = [row["embedding"] for row in rows]
    if len(vectors) != len(texts):
        raise RuntimeError("Jina returned a different number of embeddings than requested.")
    return vectors
