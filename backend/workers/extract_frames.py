"""Extract still frames from the converted video."""

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from db.repositories.frames import insert_frames
from media.ffmpeg import extract_frames as ffmpeg_extract_frames
from models.frame import FrameDocument
from storage.files import get_storage
from workers.celery_app import celery_app
from workers.progress import mark_failed, mark_stage


@celery_app.task(name="workers.extract_frames.extract_frames")
def extract_frames(previous: dict[str, Any]) -> dict[str, Any]:
    """Sample frames for visual search and the chunk viewer."""
    video_id = previous["video_id"]
    mark_stage(video_id, "extract_frames", 0.65)
    try:
        raw_frames = ffmpeg_extract_frames(
            previous["converted_path"],
            get_storage().frames_path(video_id),
        )
        now = datetime.now(timezone.utc)
        documents = [
            FrameDocument(
                _id=str(uuid4()),
                video_id=video_id,
                timestamp_seconds=float(item["timestamp_seconds"]),
                path=item["path"],
                scene_change=bool(item.get("scene_change")),
                created_at=now,
            )
            for item in raw_frames
        ]
        insert_frames(documents)
    except Exception as exc:
        mark_failed(video_id, str(exc))
        raise
    previous["frame_count"] = len(documents)
    return previous
