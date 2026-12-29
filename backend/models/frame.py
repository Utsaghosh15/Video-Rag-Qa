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
    description: str | None = None
    visible_text: str | None = None
    vision_model: str | None = None
    duplicate_of: str | None = None
    scene_change: bool = False
    ocr_text: str | None = None
    created_at: datetime

    model_config = {"populate_by_name": True}