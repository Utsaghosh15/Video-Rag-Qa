"""Frame repository."""

from db.collections import FRAMES
from db.mongodb import get_database
from models.frame import FrameDocument


def _col():
    return get_database()[FRAMES]


def insert_frames(documents: list[FrameDocument]) -> list[FrameDocument]:
    """Insert extracted frame documents."""
    if documents:
        _col().delete_many({"video_id": documents[0].video_id})
        _col().insert_many([doc.model_dump(by_alias=True) for doc in documents])
    return documents


def list_frames(video_id: str) -> list[FrameDocument]:
    """List frames for a video ordered by timestamp."""
    rows = _col().find({"video_id": video_id}).sort("timestamp_seconds", 1)
    return [FrameDocument.model_validate(row) for row in rows]


def get_frames_near(video_id: str, timestamp_seconds: float, window: float) -> list[FrameDocument]:
    """Return frames around a timestamp."""
    rows = _col().find(
        {
            "video_id": video_id,
            "timestamp_seconds": {
                "$gte": timestamp_seconds - window,
                "$lte": timestamp_seconds + window,
            },
        }
    ).sort("timestamp_seconds", 1)
    return [FrameDocument.model_validate(row) for row in rows]


def update_frame(frame_id: str, fields: dict) -> None:
    """Save visual analysis for one frame."""
    _col().update_one({"_id": frame_id}, {"$set": fields})


def get_frame(frame_id: str) -> FrameDocument | None:
    """Fetch one frame by id."""
    raw = _col().find_one({"_id": frame_id})
    return FrameDocument.model_validate(raw) if raw else None
