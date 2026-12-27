"""Video upload and playback routes."""

from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse

from api.config import get_settings
from api.schemas.video import UploadResponse
from db.repositories.jobs import insert_job
from db.repositories.videos import get_video, insert_video
from models.job import JobDocument
from models.video import VideoDocument
from storage.files import get_storage
from workers.pipeline import enqueue_ingest_pipeline

router = APIRouter()


@router.post("/upload", response_model=UploadResponse)
async def upload_video(file: UploadFile = File(...)) -> UploadResponse:
    """Accept a video file, persist it, create video/job records, and enqueue ingest."""
    
    settings = get_settings()
    filename = file.filename or "video.mp4"
    suffix = Path(filename).suffix.lower()
    
    if suffix not in settings.allowed_extensions:
        raise HTTPException(status_code=415, detail=f"Unsupported format: {suffix}")
    
    if file.content_type and file.content_type.lower() not in settings.allowed_content_types:
        # Some browsers send generic types; extension check remains authoritative.
        if file.content_type.lower() not in {"application/octet-stream"}:
            raise HTTPException(status_code=415, detail=f"Unsupported content type: {file.content_type}")

    video_id = str(uuid4())
    job_id = str(uuid4())
    storage = get_storage()
    path = await storage.save_upload(video_id, file)
    size = path.stat().st_size
    
    if size > settings.max_upload_bytes:
        path.unlink(missing_ok=True)
        raise HTTPException(status_code=413, detail="File exceeds MAX_UPLOAD_BYTES")

    now = datetime.now(timezone.utc)
    insert_video(
        VideoDocument(
            _id=video_id,
            original_filename=filename,
            content_type=file.content_type,
            original_path=str(path),
            size_bytes=size,
            status="pending",
            created_at=now,
            updated_at=now,
        )
    )
    insert_job(
        JobDocument(
            _id=job_id,
            video_id=video_id,
            status="pending",
            stage="queued",
            created_at=now,
            updated_at=now,
        )
    )
    enqueue_ingest_pipeline.delay(video_id, job_id)
    return UploadResponse(video_id=video_id, job_id=job_id, filename=filename, status="pending")


@router.get("/videos/{video_id}/file")
def get_video_file(video_id: str) -> FileResponse:
    """Stream the converted MP4, or the original file if conversion is unfinished."""
    video = get_video(video_id)
    
    if video is None:
        raise HTTPException(status_code=404, detail="Video not found")
    
    path = Path(video.converted_path or video.original_path)
    
    if not path.exists():
        raise HTTPException(status_code=404, detail="Video file not found")
    
    media_type = "video/mp4" if path.suffix.lower() == ".mp4" else (video.content_type or "application/octet-stream")
    
    return FileResponse(path, media_type=media_type, filename=path.name)
