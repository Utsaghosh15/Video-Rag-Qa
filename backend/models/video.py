"""Video document model."""

from datetime import datetime

from pydantic import BaseModel, Field

from api.schemas.job import JobStatus
from api.schemas.video import VideoProbe


class VideoDocument(BaseModel):
    """Persisted video record."""

    id: str = Field(alias="_id")
    original_filename: str
    content_type: str | None = None
    original_path: str
    converted_path: str | None = None
    size_bytes: int
    status: JobStatus = "pending"
    probe: VideoProbe | None = None
    approved: bool = False
    indexed: bool = False
    created_at: datetime
    updated_at: datetime

    model_config = {"populate_by_name": True}
