"""Summary, refresh, and approval routes."""

from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException

from api.config import get_settings
from api.schemas.summary import SummaryResponse
from db.repositories.jobs import get_job_by_video_id, update_job_by_video_id
from db.repositories.summaries import get_summary, upsert_summary
from db.repositories.videos import get_video, update_video
from workers.pipeline import enqueue_index_pipeline
from workers.summarize import summarize_video

router = APIRouter()


def _summary_response(video_id: str) -> SummaryResponse:
    settings = get_settings()
    video = get_video(video_id)
    job = get_job_by_video_id(video_id)
    if video is None or job is None:
        raise HTTPException(status_code=404, detail="Video not found")
    summary = get_summary(video_id)
    count = summary.generation_count if summary else 0
    return SummaryResponse(
        video_id=video_id,
        status=job.status,
        summary=summary.summary if summary else None,
        sections=summary.sections if summary else [],
        generation_count=count,
        generations_remaining=max(settings.max_summary_generations - count, 0),
        approved=summary.approved if summary else False,
        approved_at=summary.approved_at if summary else None,
    )


@router.get("/summary/{video_id}", response_model=SummaryResponse)
async def get_summary_route(video_id: str) -> SummaryResponse:
    """Return the stored summary for a processed video."""
    return _summary_response(video_id)


@router.post("/summary/{video_id}/refresh", response_model=SummaryResponse)
async def refresh_summary(video_id: str) -> SummaryResponse:
    """Regenerate the summary if the refresh limit has not been reached."""
    settings = get_settings()
    summary = get_summary(video_id)
    job = get_job_by_video_id(video_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Video not found")
    if summary and summary.approved:
        raise HTTPException(status_code=409, detail="Approved summaries cannot be refreshed")
    if summary and summary.generation_count >= settings.max_summary_generations:
        raise HTTPException(status_code=429, detail="Summary generation limit reached")
    if job.status not in {"awaiting_approval", "failed"}:
        raise HTTPException(status_code=409, detail="Summary is not ready to refresh")
    summarize_video.delay({"video_id": video_id, "job_id": job.id})
    update_job_by_video_id(video_id, {"status": "running", "stage": "summarize"})
    return _summary_response(video_id)


@router.post("/videos/{video_id}/approve", response_model=SummaryResponse)
async def approve_summary(video_id: str) -> SummaryResponse:
    """Approve the current summary and enqueue chunking plus Qdrant indexing."""
    video = get_video(video_id)
    summary = get_summary(video_id)
    job = get_job_by_video_id(video_id)
    if video is None or job is None:
        raise HTTPException(status_code=404, detail="Video not found")
    if summary is None:
        raise HTTPException(status_code=409, detail="Summary is not ready")
    if summary.approved:
        return _summary_response(video_id)
    if job.status != "awaiting_approval":
        raise HTTPException(status_code=409, detail="Video is not awaiting approval")

    now = datetime.now(timezone.utc)
    summary.approved = True
    summary.approved_at = now
    summary.updated_at = now
    upsert_summary(summary)
    update_video(video_id, {"approved": True, "status": "indexing"})
    update_job_by_video_id(video_id, {"status": "indexing", "stage": "chunk"})
    enqueue_index_pipeline.delay(video_id)
    return _summary_response(video_id)
