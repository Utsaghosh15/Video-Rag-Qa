"""Qdrant embedding repository."""

from datetime import datetime, timezone

from qdrant_client.http.models import FieldCondition, Filter, MatchValue, PointStruct

from api.config import get_settings
from db.qdrant import ensure_collection, get_qdrant
from models.embedding import EmbeddingKind, EmbeddingPoint


def insert_embeddings(points: list[EmbeddingPoint]) -> list[EmbeddingPoint]:
    """Upsert embedding points into Qdrant."""
    if not points:
        return points
    ensure_collection()
    settings = get_settings()
    get_qdrant().upsert(
        collection_name=settings.qdrant_collection,
        points=[
            PointStruct(
                id=point.id,
                vector=point.embedding,
                payload={
                    "video_id": point.video_id,
                    "kind": point.kind,
                    "source_id": point.source_id,
                    "text": point.text,
                    "timestamp_seconds": point.timestamp_seconds,
                    "created_at": point.created_at.isoformat(),
                },
            )
            for point in points
        ],
    )
    return points


def delete_video_embeddings(video_id: str) -> None:
    """Delete all Qdrant points for a video."""
    ensure_collection()
    settings = get_settings()
    get_qdrant().delete(
        collection_name=settings.qdrant_collection,
        points_selector=Filter(
            must=[FieldCondition(key="video_id", match=MatchValue(value=video_id))]
        ),
    )


def vector_search(
    video_id: str,
    query_embedding: list[float],
    *,
    kind: EmbeddingKind | None = None,
    limit: int = 8,
) -> list[EmbeddingPoint]:
    """Search Qdrant for chunks belonging to one video."""
    ensure_collection()
    settings = get_settings()
    must = [FieldCondition(key="video_id", match=MatchValue(value=video_id))]
    if kind:
        must.append(FieldCondition(key="kind", match=MatchValue(value=kind)))
    hits = get_qdrant().query_points(
        collection_name=settings.qdrant_collection,
        query=query_embedding,
        query_filter=Filter(must=must),
        limit=limit,
        with_payload=True,
    ).points
    results: list[EmbeddingPoint] = []
    for hit in hits:
        payload = hit.payload or {}
        results.append(
            EmbeddingPoint(
                id=str(hit.id),
                video_id=payload.get("video_id", video_id),
                kind=payload.get("kind", "transcript"),
                source_id=payload.get("source_id", ""),
                text=payload.get("text"),
                timestamp_seconds=payload.get("timestamp_seconds"),
                embedding=[],
                created_at=_parse_created_at(payload.get("created_at")),
            )
        )
    return results


def _parse_created_at(value: object) -> datetime:
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value)
        except ValueError:
            pass
    return datetime.now(timezone.utc)
