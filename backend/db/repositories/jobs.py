"""Job repository."""

from datetime import datetime, timezone

from db.collections import JOBS
from db.mongodb import get_database
from models.job import JobDocument


def _col():
    return get_database()[JOBS]


def insert_job(document: JobDocument) -> JobDocument:
    """Insert an ingest job."""
    _col().insert_one(document.model_dump(by_alias=True))
    return document


def get_job_by_video_id(video_id: str) -> JobDocument | None:
    """Fetch the ingest job for a video."""
    raw = _col().find_one({"video_id": video_id})
    return JobDocument.model_validate(raw) if raw else None


def update_job(job_id: str, fields: dict) -> JobDocument:
    """Patch job status, stage, progress, or error."""
    fields = {**fields, "updated_at": datetime.now(timezone.utc)}
    _col().update_one({"_id": job_id}, {"$set": fields})
    raw = _col().find_one({"_id": job_id})
    if raw is None:
        raise KeyError(f"Job {job_id} not found")
    return JobDocument.model_validate(raw)


def update_job_by_video_id(video_id: str, fields: dict) -> JobDocument:
    """Patch the job that belongs to a video."""
    job = get_job_by_video_id(video_id)
    if job is None:
        raise KeyError(f"Job for video {video_id} not found")
    return update_job(job.id, fields)
