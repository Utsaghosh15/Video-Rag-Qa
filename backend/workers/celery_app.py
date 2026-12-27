"""Celery application configured with Redis."""

from celery import Celery

from api.config import get_settings

settings = get_settings()

celery_app = Celery(
    "vidai",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=[
        "workers.validate",
        "workers.convert",
        "workers.split",
        "workers.transcribe",
        "workers.extract_frames",
        "workers.describe_frames",
        "workers.summarize",
        "workers.chunk",
        "workers.embed",
        "workers.pipeline",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
)
