"""Visual analysis, combined summaries, and transcription tests."""

import json
import shutil
import subprocess
from pathlib import Path
from datetime import datetime, timezone

import httpx
import pytest

from api.config import get_settings
from media import llm, vision, whisperx
from models.frame import FrameDocument
from models.transcript import TranscriptDocument, TranscriptSegment


@pytest.fixture
def local_settings(monkeypatch):
    settings = get_settings().model_copy(
        update={
            "vision_provider": "ollama",
            "llm_provider": "ollama",
            "openai_api_key": "",
            "ollama_vision_model": "qwen2.5vl:3b",
            "ollama_llm_model": "",
            "whisper_backend": "faster-whisper",
        }
    )
    for module in (llm, vision, whisperx):
        monkeypatch.setattr(module, "get_settings", lambda: settings)
    return settings


@pytest.fixture
def video(tmp_path):
    if not shutil.which("ffmpeg"):
        pytest.skip("FFmpeg is required")
    path = tmp_path / "video.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-f", "lavfi", "-i", "testsrc=size=320x240:rate=10:duration=1",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
            str(path),
        ],
        check=True,
    )
    return path


def make_frame(index=0, **kwargs):
    return FrameDocument(
        _id=f"frame-{index}",
        video_id="video",
        timestamp_seconds=float(index * 5),
        path=f"/tmp/frame-{index}.jpg",
        created_at=datetime.now(timezone.utc),
        **kwargs,
    )


def test_short_video_extracts_frame_and_ollama_reads_it(video, tmp_path, local_settings, monkeypatch):
    from media.ffmpeg import extract_frames

    frames = extract_frames(video, tmp_path / "frames")
    assert len(frames) == 1
    assert frames[0]["timestamp_seconds"] == 0

    def post(url, **kwargs):
        message = kwargs["json"]["messages"][-1]
        assert message["images"]
        return httpx.Response(
            200,
            json={"message": {"content": "DESCRIPTION: A whiteboard.\nVISIBLE TEXT:\nE = mc^2"}},
        )

    monkeypatch.setattr(llm.httpx, "post", post)
    result = vision.describe_image(frames[0]["path"])
    assert result["description"] == "A whiteboard."
    assert result["visible_text"] == "E = mc^2"


def test_missing_ollama_model_reports_download_command(local_settings, monkeypatch):
    monkeypatch.setattr(
        llm.httpx, "post", lambda *args, **kwargs: httpx.Response(404, json={"error": "not found"})
    )
    with pytest.raises(RuntimeError, match="ollama pull qwen2.5vl:3b"):
        llm.ollama_chat("", "Hello")


def test_summary_uses_visuals_without_speech(local_settings, monkeypatch):
    captured = []

    def complete(system, user, **kwargs):
        captured.append(user)
        return json.dumps({"summary": "The board shows E = mc^2.", "sections": []})

    monkeypatch.setattr(llm, "chat_complete", complete)
    frame = make_frame(description="A whiteboard.", visible_text="E = mc^2")
    result = llm.summarize_transcript("", [], frames=[frame])
    assert "E = mc^2" in captured[0]
    assert result["summary"] == "The board shows E = mc^2."


def test_long_summary_includes_end_of_video(local_settings, monkeypatch):
    captured = []

    def complete(system, user, **kwargs):
        captured.append(user)
        if kwargs.get("json_output"):
            return json.dumps({"summary": "Combined summary", "sections": []})
        return " ".join(word for word in user.split() if word.startswith("segment-"))[-500:]

    monkeypatch.setattr(llm, "chat_complete", complete)
    segments = [
        TranscriptSegment(start_seconds=i, end_seconds=i + 1, text=f"segment-{i} " + "a" * 500)
        for i in range(50)
    ]
    llm.summarize_transcript(" ".join(s.text for s in segments), segments)
    assert any("segment-49" in prompt for prompt in captured)
    assert "segment-49" in captured[-1]


def test_chunks_include_visuals_and_respect_cap(monkeypatch):
    from workers import chunk

    now = datetime.now(timezone.utc)
    transcript = TranscriptDocument(
        _id="t",
        video_id="video",
        segments=[
            TranscriptSegment(start_seconds=i * 40, end_seconds=i * 40 + 35, text=f"Speech {i}")
            for i in range(10)
        ],
        full_text="Speech",
        created_at=now,
    )
    frames = [
        make_frame(0, description="Board", visible_text="Equation"),
        make_frame(1, description="Board", visible_text="Equation", duplicate_of="frame-0"),
        make_frame(2, description="Slide", visible_text="Conclusion"),
        make_frame(3),
    ]
    monkeypatch.setattr(chunk, "get_transcript", lambda _: transcript)
    monkeypatch.setattr(chunk, "get_summary", lambda _: None)
    monkeypatch.setattr(chunk, "list_frames", lambda _: frames)
    chunks = chunk.build_chunks("video")
    visual = [c for c in chunks if c.kind == "frame"]
    assert [c.source_id for c in visual] == ["frame-0", "frame-2"]
    assert "Equation" in visual[0].text
    assert visual[0].end_seconds == 5

    limited = chunk._limit_chunks(chunks, 4)
    assert len(limited) == 4
    assert {c.kind for c in limited} == {"transcript", "frame"}


def test_transcription_decodes_audio_and_reports_errors(video, local_settings, monkeypatch):
    import sys
    from types import SimpleNamespace

    import numpy as np

    class FakeModel:
        def __init__(self, *args, **kwargs):
            assert kwargs["compute_type"] == local_settings.whisperx_compute_type

        def transcribe(self, audio, language=None):
            assert isinstance(audio, np.ndarray)
            assert audio.dtype == np.float32
            assert len(audio) > 10000
            return iter([SimpleNamespace(start=0, end=1, text=" Hello ")]), SimpleNamespace(language="en")

    monkeypatch.setitem(sys.modules, "whisperx", None)
    monkeypatch.setitem(sys.modules, "faster_whisper", SimpleNamespace(WhisperModel=FakeModel))
    assert whisperx.transcribe(video)["full_text"] == "Hello"

    def fail(*args, **kwargs):
        raise RuntimeError("decoder failure")

    monkeypatch.setattr(whisperx, "_transcribe_faster_whisper", fail)
    with pytest.raises(RuntimeError, match="Transcription failed: decoder failure"):
        whisperx.transcribe(video)


def test_mlx_transcription_maps_segments(video, local_settings, monkeypatch):
    import sys
    from types import SimpleNamespace

    import numpy as np

    settings = local_settings.model_copy(
        update={
            "whisper_backend": "mlx",
            "mlx_whisper_model": "mlx-community/whisper-large-v3-turbo",
        }
    )
    monkeypatch.setattr(whisperx, "get_settings", lambda: settings)

    def transcribe(audio, **kwargs):
        assert isinstance(audio, np.ndarray)
        assert kwargs["path_or_hf_repo"] == "mlx-community/whisper-large-v3-turbo"
        return {
            "language": "en",
            "segments": [{"start": 0.0, "end": 1.2, "text": " Hello from MLX "}],
            "text": "Hello from MLX",
        }

    monkeypatch.setitem(sys.modules, "mlx_whisper", SimpleNamespace(transcribe=transcribe))
    result = whisperx.transcribe(video)
    assert result["full_text"] == "Hello from MLX"
    assert result["language"] == "en"
    assert result["segments"][0].start_seconds == 0.0
    assert result["segments"][0].end_seconds == 1.2


def test_visual_worker_reuses_unchanged_frames(local_settings, monkeypatch):
    from workers import describe_frames

    frames = [make_frame(i) for i in range(3)]
    saved = {}
    calls = []
    monkeypatch.setattr(describe_frames, "get_settings", lambda: local_settings)
    monkeypatch.setattr(describe_frames, "list_frames", lambda _: frames)
    monkeypatch.setattr(describe_frames, "update_frame", lambda key, value: saved.update({key: value}))
    monkeypatch.setattr(describe_frames, "mark_stage", lambda *args, **kwargs: None)
    monkeypatch.setattr(describe_frames, "_scene_times", lambda *_: [])
    ocr = {
        frames[0].path: "",
        frames[1].path: "",
        frames[2].path: "Exam date Friday",
    }
    monkeypatch.setattr(describe_frames, "read_text", ocr.__getitem__)

    def describe(path):
        calls.append(path)
        return {"description": "Scene", "visible_text": ocr[path], "vision_model": "qwen2.5vl:3b"}

    monkeypatch.setattr(describe_frames, "describe_image", describe)
    assert describe_frames.analyze_video_frames("video") == 2
    assert calls == [frames[0].path, frames[2].path]
    assert saved["frame-1"]["duplicate_of"] == "frame-0"


def test_scene_detection_and_text_change(tmp_path):
    from media.ffmpeg import detect_scene_changes
    from media.ocr import read_text, text_changed

    if not shutil.which("ffmpeg"):
        pytest.skip("FFmpeg is required")
    video = tmp_path / "cut.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-f", "lavfi", "-i", "color=c=black:s=320x240:d=2",
            "-f", "lavfi", "-i", "color=c=white:s=320x240:d=2",
            "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0,fps=10,format=yuv420p",
            "-c:v", "libx264",
            str(video),
        ],
        check=True,
    )
    times = detect_scene_changes(video)
    assert times
    assert any(1.5 <= timestamp <= 2.5 for timestamp in times)
    assert text_changed("", "Exam date Friday")
    assert not text_changed("Exam date Friday", "Exam date Friday")
    image = Path("/tmp/vidai-ocr.png")
    if image.exists():
        text = read_text(image)
        assert "Friday" in text
