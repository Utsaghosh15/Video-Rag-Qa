"""Summary repository."""

from db.collections import SUMMARIES
from db.mongodb import get_database
from models.summary import SummaryDocument


def _col():
    return get_database()[SUMMARIES]


def upsert_summary(document: SummaryDocument) -> SummaryDocument:
    """Insert or replace the summary for a video."""
    _col().replace_one({"video_id": document.video_id}, document.model_dump(by_alias=True), upsert=True)
    return document


def get_summary(video_id: str) -> SummaryDocument | None:
    """Fetch the summary for a video."""
    raw = _col().find_one({"video_id": video_id})
    return SummaryDocument.model_validate(raw) if raw else None
