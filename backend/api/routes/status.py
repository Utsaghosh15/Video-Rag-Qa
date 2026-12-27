"""Processing status and chunk routes."""

from fastapi import APIRouter, HTTPException

from api.config import get_settings
from api.schemas.chunk import ChunkItem, ChunkListResponse
from api.schemas.video import StatusResponse
from db.repositories.chunks import list_chunks
from db.repositories.jobs import get_job_by_video_id
from db.repositories.videos import get_video

router = APIRouter()


@router.get("/status/{video_id}", response_model=StatusResponse)
async def get_status(video_id: str) -> StatusResponse:
    """Return ingest status for a video."""
    video = get_video(video_id)
    job = get_job_by_video_id(video_id)
    if video is None or job is None:
        raise HTTPException(status_code=404, detail="Video not found")

    return StatusResponse(
        video_id=video_id,
        job_id=job.id,
        status=job.status,
        stage=job.stage,
        progress=job.progress,
        error=job.error,
        probe=job.probe or video.probe,
        approved=video.approved,
        indexed=video.indexed,
        updated_at=job.updated_at,
    )


@router.get("/videos/{video_id}/chunks", response_model=ChunkListResponse)
async def get_chunks(video_id: str) -> ChunkListResponse:
    """Return the chunk list for a video."""
    if get_video(video_id) is None:
        raise HTTPException(status_code=404, detail="Video not found")
    settings = get_settings()
    chunks = list_chunks(video_id)
    
    return ChunkListResponse(
        video_id=video_id,
        chunk_count=len(chunks),
        max_chunks=settings.max_chunks_per_video,
        indexed=any(chunk.indexed for chunk in chunks),
        chunks=[
            ChunkItem(
                id=chunk.id,
                video_id=chunk.video_id,
                kind=chunk.kind,
                text=chunk.text,
                start_seconds=chunk.start_seconds,
                end_seconds=chunk.end_seconds,
                source_id=chunk.source_id,
                indexed=chunk.indexed,
            )
            for chunk in chunks
        ],
    )
