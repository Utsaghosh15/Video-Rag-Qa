"""Embed approved chunks and store vectors in Qdrant."""

from datetime import datetime, timezone
from typing import Any

from db.repositories.chunks import list_chunks, mark_indexed
from db.repositories.embeddings import delete_video_embeddings, insert_embeddings
from db.repositories.videos import update_video
from media.llm import embed_texts
from models.embedding import EmbeddingPoint
from workers.celery_app import celery_app
from workers.progress import mark_failed, mark_stage


@celery_app.task(name="workers.embed.embed_video")
def embed_video(previous: dict[str, Any] | str) -> dict[str, Any]:
    """Create embeddings for approved chunks and mark the video ready."""
    payload = previous if isinstance(previous, dict) else {"video_id": previous}
    video_id = payload["video_id"]
    mark_stage(video_id, "embed", 0.95, status="indexing")
    try:
        chunks = list_chunks(video_id)
        vectors = embed_texts([chunk.text or " " for chunk in chunks]) if chunks else []
        now = datetime.now(timezone.utc)
        points = [
            EmbeddingPoint(
                id=chunk.id,
                video_id=video_id,
                kind=chunk.kind,
                source_id=chunk.source_id or chunk.id,
                text=chunk.text,
                timestamp_seconds=chunk.start_seconds,
                embedding=vector,
                created_at=now,
            )
            for chunk, vector in zip(chunks, vectors, strict=False)
        ]
        delete_video_embeddings(video_id)
        insert_embeddings(points)
        mark_indexed(video_id)
        mark_stage(video_id, "ready", 1.0, status="ready")
        update_video(video_id, {"status": "ready", "indexed": True, "approved": True})
    except Exception as exc:
        mark_failed(video_id, str(exc))
        raise
    payload["embedded"] = len(points)
    return payload
