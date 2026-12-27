"""Qdrant client helpers."""

from functools import lru_cache

from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance, VectorParams

from api.config import get_settings


@lru_cache
def get_qdrant() -> QdrantClient:
    """Return a cached Qdrant client."""
    settings = get_settings()
    kwargs: dict = {"url": settings.qdrant_url}
    if settings.qdrant_api_key:
        kwargs["api_key"] = settings.qdrant_api_key
    return QdrantClient(**kwargs)


def ensure_collection() -> None:
    """Create the embeddings collection if it does not exist."""
    settings = get_settings()
    client = get_qdrant()
    existing = {item.name for item in client.get_collections().collections}
    if settings.qdrant_collection in existing:
        return
    client.create_collection(
        collection_name=settings.qdrant_collection,
        vectors_config=VectorParams(
            size=settings.embedding_dimensions,
            distance=Distance.COSINE,
        ),
    )
