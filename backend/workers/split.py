"""Split converted videos into processing segments."""

from typing import Any

from media.ffmpeg import split_video as ffmpeg_split
from storage.files import get_storage
from workers.celery_app import celery_app
from workers.progress import mark_failed, mark_stage


@celery_app.task(name="workers.split.split_video")
def split_video(previous: dict[str, Any]) -> dict[str, Any]:
    """Split the converted MP4 into segments for later work."""
    video_id = previous["video_id"]
    mark_stage(video_id, "split", 0.35)
    try:
        output_dir = get_storage().converted_path(video_id).parent / "segments"
        segments = ffmpeg_split(
            previous["converted_path"],
            output_dir,
            segment_seconds=60.0,
        )
    except Exception as exc:
        mark_failed(video_id, str(exc))
        raise
    previous["segments"] = segments
    return previous
