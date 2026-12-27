"""Extracted frame document model."""

from datetime import datetime

from pydantic import BaseModel, Field


class FrameDocument(BaseModel):
    """A still frame sampled from a video."""

    id: str = Field(alias="_id")
    video_id: str
    timestamp_seconds: float
    path: str
    width: int | None = None
    height: int | None = None
    created_at: datetime

    model_config = {"populate_by_name": True}