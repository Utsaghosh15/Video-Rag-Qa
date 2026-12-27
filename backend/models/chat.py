"""Chat thread and message document models."""

from datetime import datetime

from pydantic import BaseModel, Field

from api.schemas.ask import TimestampCitation


class ChatMessageDocument(BaseModel):
    """One user or assistant turn."""

    role: str
    content: str
    timestamps: list[TimestampCitation] = Field(default_factory=list)
    screenshot_path: str | None = None
    created_at: datetime


class ChatThreadDocument(BaseModel):
    """Conversation about a single video."""

    id: str = Field(alias="_id")
    video_id: str
    messages: list[ChatMessageDocument] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime

    model_config = {"populate_by_name": True}