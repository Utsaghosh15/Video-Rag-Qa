"""Convert source videos to H.264/AAC MP4."""

from typing import Any

from api.schemas.video import VideoProbe
from db.repositories.videos import update_video
from media.ffmpeg import convert_to_h264_aac_mp4
from storage.files import get_storage
from workers.celery_app import celery_app
from workers.progress import mark_failed, mark_stage


@celery_app.task(name="workers.convert.convert_video")
def convert_video(previous: dict[str, Any]) -> dict[str, Any]:
    """Normalize the source file to H.264/AAC MP4."""
    video_id = previous["video_id"]
    mark_stage(video_id, "convert", 0.25)
    try:
        probe_result = VideoProbe.model_validate(previous["probe"])
        dest = get_storage().converted_path(video_id)
        convert_to_h264_aac_mp4(previous["original_path"], dest, probe_result)
        update_video(video_id, {"converted_path": str(dest)})
    except Exception as exc:
        mark_failed(video_id, str(exc))
        raise
    previous["converted_path"] = str(dest)
    return previous
