"""Qdrant embedding point model."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

EmbeddingKind = Literal["transcript", "frame", "summary"]


class EmbeddingPoint(BaseModel):
    """A vector stored in Qdrant, with payload used for filtering and citations."""

    id: str
    video_id: str
    kind: EmbeddingKind
    source_id: str
    text: str | None = None
    timestamp_seconds: float | None = None
    embedding: list[float] = Field(default_factory=list)
    created_at: datetime