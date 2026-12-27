"""Chunk repository."""

from db.collections import CHUNKS
from db.mongodb import get_database
from models.chunk import ChunkDocument


def _col():
    return get_database()[CHUNKS]


def replace_chunks(video_id: str, documents: list[ChunkDocument]) -> list[ChunkDocument]:
    """Replace all chunks for a video."""
    _col().delete_many({"video_id": video_id})
    if documents:
        _col().insert_many([doc.model_dump(by_alias=True) for doc in documents])
    return documents


def list_chunks(video_id: str) -> list[ChunkDocument]:
    """List chunks for a video ordered by start time."""
    rows = _col().find({"video_id": video_id}).sort("start_seconds", 1)
    return [ChunkDocument.model_validate(row) for row in rows]


def get_chunk(chunk_id: str) -> ChunkDocument | None:
    """Fetch one chunk by id."""
    raw = _col().find_one({"_id": chunk_id})
    return ChunkDocument.model_validate(raw) if raw else None


def mark_indexed(video_id: str) -> None:
    """Mark every chunk for a video as indexed in Qdrant."""
    _col().update_many({"video_id": video_id}, {"$set": {"indexed": True}})
