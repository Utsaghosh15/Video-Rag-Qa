"""Upload, probe, and processing-status schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from api.schemas.job import JobStatus, ProcessingStage


class VideoProbe(BaseModel):
    """Container and stream facts collected during validation."""

    container: str | None = None
    duration_seconds: float | None = None
    size_bytes: int | None = None
    width: int | None = None
    height: int | None = None
    rotation_degrees: int = 0
    is_variable_frame_rate: bool = False
    has_audio: bool = False
    video_codec: str | None = None
    audio_codec: str | None = None
    avg_frame_rate: str | None = None


class UploadResponse(BaseModel):
    """Response returned after a video is accepted for processing."""

    video_id: str
    job_id: str
    filename: str
    status: JobStatus = "pending"


class StatusResponse(BaseModel):
    """Current ingest status for a video."""

    video_id: str
    job_id: str
    status: JobStatus
    stage: ProcessingStage
    progress: float = Field(ge=0.0, le=1.0, default=0.0)
    error: str | None = None
    probe: VideoProbe | None = None
    approved: bool = False
    indexed: bool = False
    updated_at: datetime | None = None


AllowedExtension = Literal[".mp4", ".mov", ".webm", ".mkv"]
