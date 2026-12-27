"""Summary response schema."""

from datetime import datetime

from pydantic import BaseModel, Field

from api.schemas.job import JobStatus


class SummarySection(BaseModel):
    """A titled span of the generated summary."""

    title: str
    text: str
    start_seconds: float | None = None
    end_seconds: float | None = None


class SummaryResponse(BaseModel):
    """Video summary returned after ingest, including approval state."""

    video_id: str
    status: JobStatus
    summary: str | None = None
    sections: list[SummarySection] = Field(default_factory=list)
    generation_count: int = 0
    generations_remaining: int = 0
    approved: bool = False
    approved_at: datetime | None = None
