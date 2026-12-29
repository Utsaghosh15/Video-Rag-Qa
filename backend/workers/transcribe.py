"""Transcribe video audio with MLX Whisper, WhisperX, or faster-whisper."""

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from db.repositories.transcripts import upsert_transcript
from media.whisperx import transcribe
from models.transcript import TranscriptDocument, TranscriptSegment
from workers.celery_app import celery_app
from workers.progress import mark_failed, mark_stage


@celery_app.task(name="workers.transcribe.transcribe_video")
def transcribe_video(previous: dict[str, Any]) -> dict[str, Any]:
    """Produce a timed transcript for the converted video."""
    
    video_id = previous["video_id"]
    mark_stage(video_id, "transcribe", 0.5)
    probe = previous.get("probe") or {}
    
    try:
        if not probe.get("has_audio", True):
            result = {"language": None, "segments": [], "full_text": ""}
        else:
            result = transcribe(previous["converted_path"])
        segments = [
            item if isinstance(item, TranscriptSegment) else TranscriptSegment.model_validate(item)
            for item in result.get("segments") or []
        ]
        document = TranscriptDocument(
            _id=str(uuid4()),
            video_id=video_id,
            language=result.get("language"),
            segments=segments,
            full_text=result.get("full_text") or "",
            created_at=datetime.now(timezone.utc),
        )
        upsert_transcript(document)
    except Exception as exc:
        mark_failed(video_id, str(exc))
        raise
    
    previous["transcript"] = document.full_text
    
    return previous
