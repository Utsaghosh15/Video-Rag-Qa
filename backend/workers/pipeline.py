"""Ingest and indexing pipeline orchestration."""

from celery import chain

from db.repositories.jobs import update_job_by_video_id
from workers.celery_app import celery_app
from workers.chunk import chunk_video
from workers.convert import convert_video
from workers.describe_frames import describe_frames
from workers.embed import embed_video
from workers.extract_frames import extract_frames
from workers.split import split_video
from workers.summarize import summarize_video
from workers.transcribe import transcribe_video
from workers.validate import validate_video

INGEST_STAGES = (
    "validate",
    "convert",
    "split",
    "transcribe",
    "extract_frames",
    "describe_frames",
    "summarize",
)

INDEX_STAGES = (
    "chunk",
    "embed",
)


def build_ingest_chain(video_id: str, job_id: str) -> chain:
    """Return the Celery chain that stops at summary approval."""
    return chain(
        validate_video.s(video_id, job_id),
        convert_video.s(),
        split_video.s(),
        transcribe_video.s(),
        extract_frames.s(),
        describe_frames.s(),
        summarize_video.s(),
    )


def build_index_chain(video_id: str) -> chain:
    """Return the Celery chain that chunks and embeds after approval."""
    return chain(
        chunk_video.s(video_id),
        embed_video.s(),
    )


@celery_app.task(name="workers.pipeline.enqueue_ingest_pipeline")
def enqueue_ingest_pipeline(video_id: str, job_id: str) -> str:
    """Enqueue the ingest chain and return the root task id."""
    async_result = build_ingest_chain(video_id, job_id).apply_async()
    update_job_by_video_id(video_id, {"celery_task_id": async_result.id, "status": "running"})
    return async_result.id


@celery_app.task(name="workers.pipeline.enqueue_index_pipeline")
def enqueue_index_pipeline(video_id: str) -> str:
    """Enqueue chunking and Qdrant indexing after summary approval."""
    async_result = build_index_chain(video_id).apply_async()
    update_job_by_video_id(
        video_id,
        {"celery_task_id": async_result.id, "status": "indexing", "stage": "chunk"},
    )
    return async_result.id
