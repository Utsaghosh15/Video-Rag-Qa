"""Describe sampled video frames before generating the summary."""

from typing import Any

from api.config import get_settings
from db.repositories.frames import list_frames, update_frame
from media.vision import describe_image, frame_signature, nearly_identical, select_evenly
from workers.celery_app import celery_app
from workers.progress import mark_failed, mark_stage


def analyze_video_frames(video_id: str) -> int:
    """Analyze frames across the video and persist their descriptions."""
    settings = get_settings()
    provider = settings.resolved_vision_provider
    if provider == "disabled":
        return 0

    frames = list_frames(video_id)
    if not frames:
        raise RuntimeError("No video frames were extracted for visual analysis")
    selected = select_evenly(frames, settings.max_vision_frames)
    model = settings.openai_vision_model if provider == "openai" else settings.ollama_vision_model

    previous_frame = None
    previous_signature = b""
    for index, frame in enumerate(selected):
        signature = frame_signature(frame.path)
        if previous_frame is not None and nearly_identical(previous_signature, signature):
            fields = {
                "description": previous_frame.description,
                "visible_text": previous_frame.visible_text,
                "vision_model": previous_frame.vision_model,
                "duplicate_of": previous_frame.id,
            }
        elif (frame.description or frame.visible_text) and frame.vision_model == model:
            fields = {
                "description": frame.description,
                "visible_text": frame.visible_text,
                "vision_model": frame.vision_model,
                "duplicate_of": None,
            }
        else:
            fields = {**describe_image(frame.path), "duplicate_of": None}

        update_frame(frame.id, fields)
        if not fields["duplicate_of"]:
            previous_frame = frame.model_copy(update=fields)
            previous_signature = signature
        mark_stage(video_id, "describe_frames", 0.65 + 0.14 * (index + 1) / len(selected))
    return len(selected)


@celery_app.task(name="workers.describe_frames.describe_frames")
def describe_frames(previous: dict[str, Any]) -> dict[str, Any]:
    """Run visual analysis as a pipeline stage."""
    video_id = previous["video_id"]
    mark_stage(video_id, "describe_frames", 0.65)
    try:
        previous["described_frame_count"] = analyze_video_frames(video_id)
    except Exception as exc:
        mark_failed(video_id, str(exc))
        raise
    return previous
