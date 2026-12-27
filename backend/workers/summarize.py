"""Generate or refresh a video summary and wait for approval."""

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from api.config import get_settings
from api.schemas.summary import SummarySection
from db.repositories.frames import list_frames
from db.repositories.summaries import get_summary, upsert_summary
from db.repositories.transcripts import get_transcript
from db.repositories.videos import update_video
from media.llm import summarize_transcript
from models.summary import SummaryDocument
from workers.celery_app import celery_app
from workers.describe_frames import analyze_video_frames
from workers.progress import mark_failed, mark_stage


@celery_app.task(name="workers.summarize.summarize_video")
def summarize_video(previous: dict[str, Any] | str) -> dict[str, Any]:
    """Create a summary from the transcript and pause for user approval."""
    payload = previous if isinstance(previous, dict) else {"video_id": previous}
    video_id = payload["video_id"]
    settings = get_settings()
    mark_stage(video_id, "summarize", 0.8)
    try:
        existing = get_summary(video_id)
        next_count = 1 if existing is None else existing.generation_count + 1
        if existing and existing.approved:
            raise ValueError("Approved summaries cannot be refreshed")
        if next_count > settings.max_summary_generations:
            raise ValueError("Summary generation limit reached")

        transcript = get_transcript(video_id)
        full_text = transcript.full_text if transcript else ""
        segments = transcript.segments if transcript else []
        frames = list_frames(video_id)
        # Existing videos can gain visual descriptions when their summary is refreshed.
        if (
            settings.resolved_vision_provider != "disabled"
            and frames
            and not any(frame.description or frame.visible_text for frame in frames)
        ):
            analyze_video_frames(video_id)
            frames = list_frames(video_id)
            mark_stage(video_id, "summarize", 0.8)
        generated = summarize_transcript(full_text, segments, frames=frames)
        sections = [SummarySection.model_validate(item) for item in generated.get("sections") or []]
        now = datetime.now(timezone.utc)
        document = SummaryDocument(
            _id=existing.id if existing else str(uuid4()),
            video_id=video_id,
            summary=generated["summary"],
            sections=sections,
            generation_count=next_count,
            approved=False,
            approved_at=None,
            created_at=existing.created_at if existing else now,
            updated_at=now,
        )
        upsert_summary(document)
        mark_stage(video_id, "awaiting_approval", 0.85, status="awaiting_approval")
        update_video(video_id, {"status": "awaiting_approval"})
    except Exception as exc:
        mark_failed(video_id, str(exc))
        raise
    payload["summary"] = document.summary
    return payload
