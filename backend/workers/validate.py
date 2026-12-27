"""Validate uploaded videos against format, size, and length rules."""

from pathlib import Path
from typing import Any

from api.config import get_settings
from db.repositories.jobs import update_job_by_video_id
from db.repositories.videos import get_video, update_video
from media.ffmpeg import probe
from workers.celery_app import celery_app
from workers.progress import mark_failed, mark_stage


@celery_app.task(name="workers.validate.validate_video")
def validate_video(video_id: str, job_id: str) -> dict[str, Any]:
    """Reject unsupported files and record probe metadata."""
    
    settings = get_settings()
    mark_stage(video_id, "validate", 0.1)
    video = get_video(video_id)
    
    if video is None:
        raise ValueError(f"Video {video_id} not found")

    path = Path(video.original_path)
    suffix = path.suffix.lower()
    try:
        if suffix not in settings.allowed_extensions:
            raise ValueError(f"Unsupported extension: {suffix}")
        if video.size_bytes > settings.max_upload_bytes:
            raise ValueError("File exceeds MAX_UPLOAD_BYTES")
        probe_result = probe(path)
        if (
            probe_result.duration_seconds is not None
            and probe_result.duration_seconds > settings.max_duration_seconds
        ):
            raise ValueError("Video exceeds MAX_DURATION_SECONDS")
    except Exception as exc:
        mark_failed(video_id, str(exc))
        raise

    update_video(video_id, {"probe": probe_result.model_dump()})
    update_job_by_video_id(video_id, {"probe": probe_result.model_dump(), "progress": 0.15})
    return {
        "video_id": video_id,
        "job_id": job_id,
        "probe": probe_result.model_dump(),
        "original_path": video.original_path,
    }
