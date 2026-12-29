"""Describe selected video frames before generating the summary."""

from typing import Any

from api.config import get_settings
from db.repositories.frames import list_frames, update_frame
from db.repositories.videos import get_video
from media.ffmpeg import detect_scene_changes
from media.ocr import read_text, text_changed
from media.vision import describe_image, select_evenly
from workers.celery_app import celery_app
from workers.progress import mark_failed, mark_stage


def _scene_times(video_id: str, frames: list[Any]) -> list[float]:
    stored = [frame.timestamp_seconds for frame in frames if frame.scene_change]
    if stored:
        return stored
    video = get_video(video_id)
    source = None
    if video is not None:
        source = video.converted_path or video.original_path
    if not source:
        return []
    try:
        return detect_scene_changes(source)
    except Exception:
        return []


def _near_scene(timestamp: float, scene_times: list[float]) -> bool:
    return any(abs(timestamp - scene_time) <= 1.0 for scene_time in scene_times)


def analyze_video_frames(video_id: str) -> int:
    """Analyze frames that show a new scene or new text, then persist descriptions."""
    settings = get_settings()
    provider = settings.resolved_vision_provider
    if provider == "disabled":
        return 0

    frames = list_frames(video_id)
    if not frames:
        raise RuntimeError("No video frames were extracted for visual analysis")

    model = settings.openai_vision_model if provider == "openai" else settings.ollama_vision_model
    scene_times = _scene_times(video_id, frames)
    heartbeat = settings.vision_heartbeat_seconds

    selected: list[Any] = []
    last_analyzed = None
    last_ocr = ""
    last_analyzed_at = -1e9
    ocr_by_id: dict[str, str] = {}

    for index, frame in enumerate(frames):
        ocr_text = frame.ocr_text if frame.ocr_text is not None else read_text(frame.path)
        ocr_by_id[frame.id] = ocr_text
        should_analyze = (
            last_analyzed is None
            or frame.scene_change
            or _near_scene(frame.timestamp_seconds, scene_times)
            or text_changed(last_ocr, ocr_text)
            or (
                heartbeat > 0
                and frame.timestamp_seconds - last_analyzed_at >= heartbeat
            )
        )
        if should_analyze:
            selected.append(frame)
            last_analyzed = frame
            last_ocr = ocr_text
            last_analyzed_at = frame.timestamp_seconds
        mark_stage(video_id, "describe_frames", 0.65 + 0.04 * (index + 1) / len(frames))

    if settings.max_vision_frames and len(selected) > settings.max_vision_frames:
        selected = select_evenly(selected, settings.max_vision_frames)
    selected_ids = {frame.id for frame in selected}

    previous_frame = None
    analyzed = 0
    for index, frame in enumerate(frames):
        ocr_text = ocr_by_id.get(frame.id, "")
        if frame.id not in selected_ids and previous_frame is not None:
            fields = {
                "description": previous_frame.description,
                "visible_text": previous_frame.visible_text,
                "vision_model": previous_frame.vision_model,
                "duplicate_of": previous_frame.id,
                "ocr_text": ocr_text,
            }
        elif (frame.description or frame.visible_text) and frame.vision_model == model:
            fields = {
                "description": frame.description,
                "visible_text": frame.visible_text,
                "vision_model": frame.vision_model,
                "duplicate_of": None,
                "ocr_text": ocr_text,
            }
        else:
            fields = {**describe_image(frame.path), "duplicate_of": None, "ocr_text": ocr_text}
            analyzed += 1

        update_frame(frame.id, fields)
        if not fields["duplicate_of"]:
            previous_frame = frame.model_copy(update=fields)
        mark_stage(video_id, "describe_frames", 0.69 + 0.10 * (index + 1) / len(frames))
    return analyzed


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
