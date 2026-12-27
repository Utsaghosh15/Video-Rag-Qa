"""Transcript document models."""

from datetime import datetime

from pydantic import BaseModel, Field


class TranscriptSegment(BaseModel):
    """A timed span of speech."""

    start_seconds: float
    end_seconds: float
    text: str
    speaker: str | None = None


class TranscriptDocument(BaseModel):
    """Full transcript for one video."""

    id: str = Field(alias="_id")
    video_id: str
    language: str | None = None
    segments: list[TranscriptSegment] = Field(default_factory=list)
    full_text: str = ""
    created_at: datetime

    model_config = {"populate_by_name": True}