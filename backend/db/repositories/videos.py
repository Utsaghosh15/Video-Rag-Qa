"""Video repository."""

from datetime import datetime, timezone

from db.collections import VIDEOS
from db.mongodb import get_database
from models.video import VideoDocument


def _col():
    return get_database()[VIDEOS]


def insert_video(document: VideoDocument) -> VideoDocument:
    """Insert a video document."""
    _col().insert_one(document.model_dump(by_alias=True))
    return document


def get_video(video_id: str) -> VideoDocument | None:
    """Fetch a video by id."""
    raw = _col().find_one({"_id": video_id})
    return VideoDocument.model_validate(raw) if raw else None


def update_video(video_id: str, fields: dict) -> VideoDocument:
    """Patch video fields and return the updated document."""
    fields = {**fields, "updated_at": datetime.now(timezone.utc)}
    _col().update_one({"_id": video_id}, {"$set": fields})
    updated = get_video(video_id)
    if updated is None:
        raise KeyError(f"Video {video_id} not found")
    return updated
