"""RAG chunk document stored in MongoDB."""

from datetime import datetime

from pydantic import BaseModel, Field

from api.schemas.chunk import ChunkKind


class ChunkDocument(BaseModel):
    """One searchable text chunk for a video."""

    id: str = Field(alias="_id")
    video_id: str
    kind: ChunkKind
    text: str
    start_seconds: float | None = None
    end_seconds: float | None = None
    source_id: str | None = None
    indexed: bool = False
    created_at: datetime

    model_config = {"populate_by_name": True}
