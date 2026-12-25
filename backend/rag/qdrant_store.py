"""Qdrant Cloud collection management and retrieval."""
from __future__ import annotations

from qdrant_client import QdrantClient, models
from backend import config


def get_qdrant_client() -> QdrantClient:
    if not config.QDRANT_URL or not config.QDRANT_API_KEY:
        raise RuntimeError("QDRANT_URL and QDRANT_API_KEY are required.")
    return QdrantClient(url=config.QDRANT_URL, api_key=config.QDRANT_API_KEY, timeout=30)


def ensure_collection(vector_size: int) -> None:
    client = get_qdrant_client()
    if not client.collection_exists(config.QDRANT_COLLECTION):
        client.create_collection(
            collection_name=config.QDRANT_COLLECTION,
            vectors_config=models.VectorParams(size=vector_size, distance=models.Distance.COSINE),
        )


def recreate_collection(vector_size: int) -> None:
    """Rebuild the dedicated policy collection so removed policy passages cannot linger."""
    client = get_qdrant_client()
    if client.collection_exists(config.QDRANT_COLLECTION):
        client.delete_collection(config.QDRANT_COLLECTION)
    client.create_collection(
        collection_name=config.QDRANT_COLLECTION,
        vectors_config=models.VectorParams(size=vector_size, distance=models.Distance.COSINE),
    )


def upsert_points(points: list[models.PointStruct]) -> None:
    get_qdrant_client().upsert(collection_name=config.QDRANT_COLLECTION, points=points, wait=True)


def search(vector: list[float], limit: int | None = None):
    client = get_qdrant_client()
    response = client.query_points(
        collection_name=config.QDRANT_COLLECTION,
        query=vector,
        limit=limit or config.QDRANT_TOP_K,
        with_payload=True,
    )
    return response.points
