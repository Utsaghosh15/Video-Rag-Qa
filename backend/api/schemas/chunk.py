"""Chunk list schemas for the video review UI."""

from typing import Literal

from pydantic import BaseModel, Field

ChunkKind = Literal["transcript", "summary", "frame"]


class ChunkItem(BaseModel):
    """One searchable chunk belonging to a video."""

    id: str
    video_id: str
    kind: ChunkKind
    text: str
    start_seconds: float | None = None
    end_seconds: float | None = None
    source_id: str | None = None
    indexed: bool = False


class ChunkListResponse(BaseModel):
    """All chunks currently stored for a video."""

    video_id: str
    chunk_count: int
    max_chunks: int
    indexed: bool = False
    chunks: list[ChunkItem] = Field(default_factory=list)
