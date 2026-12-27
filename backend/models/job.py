"""Ingest job document model."""

from datetime import datetime

from pydantic import BaseModel, Field

from api.schemas.job import JobStatus, ProcessingStage
from api.schemas.video import VideoProbe


class JobDocument(BaseModel):
    """Persisted Celery ingest job."""

    id: str = Field(alias="_id")
    video_id: str
    celery_task_id: str | None = None
    status: JobStatus = "pending"
    stage: ProcessingStage = "queued"
    progress: float = 0.0
    error: str | None = None
    probe: VideoProbe | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"populate_by_name": True}