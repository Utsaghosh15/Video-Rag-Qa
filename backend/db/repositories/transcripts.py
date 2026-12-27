"""Transcript repository."""

from db.collections import TRANSCRIPTS
from db.mongodb import get_database
from models.transcript import TranscriptDocument


def _col():
    return get_database()[TRANSCRIPTS]


def upsert_transcript(document: TranscriptDocument) -> TranscriptDocument:
    """Insert or replace the transcript for a video."""
    _col().replace_one({"video_id": document.video_id}, document.model_dump(by_alias=True), upsert=True)
    return document


def get_transcript(video_id: str) -> TranscriptDocument | None:
    """Fetch the transcript for a video."""
    raw = _col().find_one({"video_id": video_id})
    return TranscriptDocument.model_validate(raw) if raw else None
