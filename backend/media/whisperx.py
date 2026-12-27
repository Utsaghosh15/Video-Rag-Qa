"""Transcription helpers. Prefer WhisperX, then faster-whisper."""

from __future__ import annotations

import gc
import logging
import subprocess
from pathlib import Path
from typing import Any

from api.config import get_settings
from models.transcript import TranscriptSegment

logger = logging.getLogger(__name__)


def extract_audio(media_path: str | Path, dest: str | Path) -> Path:
    """Extract mono 16 kHz audio for speech recognition."""
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-i", str(media_path),
            "-map", "0:a:0", "-vn", "-ac", "1", "-ar", "16000",
            "-c:a", "pcm_s16le", str(dest),
        ],
        check=True,
        capture_output=True,
    )
    return dest


def load_audio(media_path: str | Path) -> Any:
    """Decode audio with FFmpeg, independently of the PyAV version."""
    import numpy as np

    result = subprocess.run(
        [
            "ffmpeg", "-v", "error", "-i", str(media_path),
            "-map", "0:a:0", "-vn", "-ac", "1", "-ar", "16000",
            "-f", "f32le", "-acodec", "pcm_f32le", "pipe:1",
        ],
        check=True,
        capture_output=True,
    )
    return np.frombuffer(result.stdout, dtype="<f4").copy()


def _transcribe_whisperx(audio: Any, settings: Any, language: str | None) -> dict[str, Any]:
    import whisperx

    device = settings.whisperx_device
    model = whisperx.load_model(
        settings.whisperx_model,
        device,
        compute_type=settings.whisperx_compute_type,
        language=language,
    )
    result = model.transcribe(audio, batch_size=8)
    detected = result.get("language") or language
    segments = segments_from_result(result)
    if segments:
        try:
            align_model, metadata = whisperx.load_align_model(
                language_code=detected or "en",
                device=device,
            )
            aligned = whisperx.align(result["segments"], align_model, metadata, audio, device)
            segments = segments_from_result(aligned) or segments
        except Exception:
            logger.warning("WhisperX alignment failed; using unaligned transcript", exc_info=True)
    return {
        "language": detected,
        "segments": segments,
        "full_text": " ".join(seg.text for seg in segments).strip(),
    }


def _transcribe_faster_whisper(audio: Any, settings: Any, language: str | None) -> dict[str, Any]:
    from faster_whisper import WhisperModel

    model = WhisperModel(
        settings.whisperx_model,
        device=settings.whisperx_device,
        compute_type=settings.whisperx_compute_type,
    )
    raw_segments, info = model.transcribe(audio, language=language)
    segments = [
        TranscriptSegment(
            start_seconds=float(item.start),
            end_seconds=float(item.end),
            text=item.text.strip(),
        )
        for item in raw_segments
        if item.text.strip()
    ]
    return {
        "language": getattr(info, "language", language),
        "segments": segments,
        "full_text": " ".join(seg.text for seg in segments).strip(),
    }


def transcribe(
    media_path: str | Path,
    *,
    language: str | None = None,
) -> dict[str, Any]:
    """Transcribe audio and return language plus timed segments."""
    settings = get_settings()
    try:
        audio = load_audio(media_path)
    except ImportError as exc:
        raise RuntimeError(
            'Transcription dependencies are missing. Install them with `pip install -e ".[transcription]"`.'
        ) from exc
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or b"").decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"Could not extract audio for transcription: {detail}") from exc

    if len(audio) == 0:
        return {"language": language, "segments": [], "full_text": ""}

    try:
        try:
            return _transcribe_whisperx(audio, settings, language)
        except ModuleNotFoundError as exc:
            if exc.name != "whisperx":
                logger.warning("WhisperX failed; trying faster-whisper", exc_info=True)
        except Exception:
            logger.warning("WhisperX failed; trying faster-whisper", exc_info=True)

        gc.collect()
        try:
            return _transcribe_faster_whisper(audio, settings, language)
        except ModuleNotFoundError as exc:
            if exc.name == "faster_whisper":
                raise RuntimeError(
                    'No transcription model library is installed. Run `pip install -e ".[transcription]"` in backend.'
                ) from exc
            logger.exception("Transcription failed")
            raise RuntimeError(f"Transcription failed: {exc}") from exc
        except Exception as exc:
            logger.exception("Transcription failed")
            raise RuntimeError(f"Transcription failed: {exc}") from exc
    finally:
        gc.collect()


def segments_from_result(result: dict[str, Any]) -> list[TranscriptSegment]:
    """Normalize a WhisperX result into TranscriptSegment models."""
    segments: list[TranscriptSegment] = []
    for item in result.get("segments") or []:
        text = str(item.get("text") or "").strip()
        if not text:
            continue
        segments.append(
            TranscriptSegment(
                start_seconds=float(item.get("start") or 0.0),
                end_seconds=float(item.get("end") or 0.0),
                text=text,
                speaker=item.get("speaker"),
            )
        )
    return segments
