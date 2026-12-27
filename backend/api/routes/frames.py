"""Visual descriptions, frame images, and video reprocessing."""

from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from db.collections import CHUNKS, FRAMES, JOBS, SUMMARIES, TRANSCRIPTS, VIDEOS
from db.mongodb import get_database
from db.repositories.embeddings import delete_video_embeddings
from db.repositories.frames import get_frame, list_frames
from db.repositories.jobs import get_job_by_video_id
from db.repositories.transcripts import get_transcript
from db.repositories.videos import get_video
from models.transcript import TranscriptSegment
from workers.pipeline import enqueue_ingest_pipeline
from workers.progress import mark_failed

router = APIRouter()
TERMINAL_STATUSES = ["awaiting_approval", "ready", "failed"]


class FrameItem(BaseModel):
    id: str
    timestamp_seconds: float
    description: str | None = None
    visible_text: str | None = None


class VideoContentResponse(BaseModel):
    video_id: str
    frames: list[FrameItem]
    transcript: list[TranscriptSegment]


@router.get("/videos/{video_id}/content", response_model=VideoContentResponse)
def get_video_content(video_id: str) -> VideoContentResponse:
    """Return speech and visual descriptions for review before approval."""
    if get_video(video_id) is None:
        raise HTTPException(status_code=404, detail="Video not found")
    transcript = get_transcript(video_id)
    return VideoContentResponse(
        video_id=video_id,
        frames=[
            FrameItem(
                id=frame.id,
                timestamp_seconds=frame.timestamp_seconds,
                description=frame.description,
                visible_text=frame.visible_text,
            )
            for frame in list_frames(video_id)
            if (frame.description or frame.visible_text) and not frame.duplicate_of
        ],
        transcript=transcript.segments if transcript else [],
    )


@router.get("/videos/{video_id}/frames/{frame_id}")
def get_frame_image(video_id: str, frame_id: str) -> FileResponse:
    frame = get_frame(frame_id)
    if frame is None or frame.video_id != video_id or not Path(frame.path).is_file():
        raise HTTPException(status_code=404, detail="Frame not found")
    return FileResponse(frame.path, media_type="image/jpeg")


@router.post("/videos/{video_id}/reprocess")
def reprocess_video(video_id: str) -> dict[str, str]:
    """Restart transcription and visual analysis for an existing video."""
    video = get_video(video_id)
    job = get_job_by_video_id(video_id)
    if video is None or job is None:
        raise HTTPException(status_code=404, detail="Video not found")
    if not Path(video.original_path).is_file():
        raise HTTPException(status_code=409, detail="The original video file is missing")

    db = get_database()
    now = datetime.now(timezone.utc)
    claimed = db[JOBS].update_one(
        {"_id": job.id, "status": {"$in": TERMINAL_STATUSES}},
        {
            "$set": {
                "status": "pending",
                "stage": "queued",
                "progress": 0.0,
                "error": None,
                "updated_at": now,
            }
        },
    )
    if claimed.modified_count != 1:
        raise HTTPException(status_code=409, detail="Video is already being processed")

    try:
        db[VIDEOS].update_one(
            {"_id": video_id},
            {"$set": {"status": "pending", "approved": False, "indexed": False, "updated_at": now}},
        )
        delete_video_embeddings(video_id)
        for collection in (CHUNKS, FRAMES, SUMMARIES, TRANSCRIPTS):
            db[collection].delete_many({"video_id": video_id})
        enqueue_ingest_pipeline.delay(video_id, job.id)
    except Exception as exc:
        mark_failed(video_id, str(exc))
        raise HTTPException(status_code=500, detail=f"Could not reprocess video: {exc}") from exc
    return {"video_id": video_id, "status": "pending"}
