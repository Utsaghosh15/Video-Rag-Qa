"""LangGraph state for video Q&A and summarization."""

from typing import Any, Literal, TypedDict

from api.schemas.ask import TimestampCitation

AgentRoute = Literal["transcript", "visual", "both", "screenshot"]


class EvidenceItem(TypedDict, total=False):
    """One retrieved piece of evidence."""

    source: str
    text: str
    start_seconds: float
    end_seconds: float
    frame_path: str
    score: float


class QAState(TypedDict, total=False):
    """Shared state passed between Q&A agents."""

    video_id: str
    question: str
    screenshot_path: str | None
    screenshot_base64: str | None
    screenshot_description: str
    route: AgentRoute
    transcript_hits: list[EvidenceItem]
    visual_hits: list[EvidenceItem]
    close_look_notes: str
    draft_answer: str
    timestamps: list[TimestampCitation]
    checked_answer: str
    checker_ok: bool
    summary: str
    extras: dict[str, Any]
