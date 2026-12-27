"""Shared job progress updates for workers."""

from db.repositories.jobs import update_job_by_video_id
from db.repositories.videos import update_video


def mark_stage(video_id: str, stage: str, progress: float, status: str = "running") -> None:
    """Update job and video status for the current pipeline stage."""
    update_job_by_video_id(
        video_id,
        {"status": status, "stage": stage, "progress": progress, "error": None},
    )
    update_video(video_id, {"status": status})


def mark_failed(video_id: str, error: str) -> None:
    """Mark the job and video as failed."""
    update_job_by_video_id(
        video_id,
        {"status": "failed", "stage": "failed", "error": error},
    )
    update_video(video_id, {"status": "failed"})
