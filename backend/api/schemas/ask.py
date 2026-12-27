"""Question-answering request and response schemas."""

from pydantic import BaseModel, Field


class TimestampCitation(BaseModel):
    """A clickable time range that supports an answer."""

    start_seconds: float = Field(ge=0.0)
    end_seconds: float | None = Field(default=None, ge=0.0)
    label: str | None = None
    source: str | None = Field(
        default=None,
        description="Evidence source, e.g. transcript, frame, or screenshot.",
    )


class AskRequest(BaseModel):
    """JSON body for /ask when no screenshot file is attached.

    Multipart requests may send `video_id`, `question`, and an optional image file.
    """

    video_id: str
    question: str = Field(min_length=1)
    screenshot_base64: str | None = Field(
        default=None,
        description="Optional screenshot as a base64-encoded image.",
    )


class AskResponse(BaseModel):
    """Grounded answer with timestamps the player can seek to."""

    video_id: str
    question: str
    answer: str
    timestamps: list[TimestampCitation] = Field(default_factory=list)
    used_screenshot: bool = False