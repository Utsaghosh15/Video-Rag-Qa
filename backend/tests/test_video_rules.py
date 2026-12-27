"""Video and summary rule configuration contracts."""

from api.config import get_settings


def test_accepted_formats() -> None:
    settings = get_settings()
    assert settings.allowed_extensions == {".mp4", ".mov", ".webm", ".mkv"}


def test_convert_target() -> None:
    settings = get_settings()
    assert settings.target_video_codec == "h264"
    assert settings.target_audio_codec == "aac"
    assert settings.target_container == "mp4"


def test_limits_are_positive() -> None:
    settings = get_settings()
    assert settings.max_upload_bytes > 0
    assert settings.max_duration_seconds > 0
    assert settings.max_summary_generations >= 1
    assert settings.max_chunks_per_video >= 1
