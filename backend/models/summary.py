"""Summary document model."""

from datetime import datetime

from pydantic import BaseModel, Field

from api.schemas.summary import SummarySection


class SummaryDocument(BaseModel):
    """Generated summary for one video."""

    id: str = Field(alias="_id")
    video_id: str
    summary: str
    sections: list[SummarySection] = Field(default_factory=list)
    generation_count: int = 1
    approved: bool = False
    approved_at: datetime | None = None
    created_at: datetime
    updated_at: datetime | None = None

    model_config = {"populate_by_name": True}
