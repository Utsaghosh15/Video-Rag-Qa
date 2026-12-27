"""Transcription helpers. Prefer WhisperX, then faster-whisper, then a stub."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from api.config import get_settings
from models.transcript import TranscriptSegment


def transcribe(
    media_path: str | Path,
    *,
    language: str | None = None,
) -> dict[str, Any]:
    """Transcribe audio and return language plus timed segments."""
    settings = get_settings()
    path = str(media_path)

    try:
        import whisperx

        device = settings.whisperx_device
        model = whisperx.load_model(
            settings.whisperx_model,
            device,
            compute_type=settings.whisperx_compute_type,
            language=language,
        )
        audio = whisperx.load_audio(path)
        result = model.transcribe(audio, batch_size=8)
        align_model, metadata = whisperx.load_align_model(
            language_code=result.get("language") or language or "en",
            device=device,
        )
        aligned = whisperx.align(
            result["segments"],
            align_model,
            metadata,
            audio,
            device,
        )
        segments = segments_from_result(aligned)
        return {
            "language": result.get("language") or language,
            "segments": segments,
            "full_text": " ".join(seg.text for seg in segments).strip(),
        }
    except Exception:
        pass

    try:
        from faster_whisper import WhisperModel

        model = WhisperModel(settings.whisperx_model, device=settings.whisperx_device)
        raw_segments, info = model.transcribe(path, language=language)
        segments = [
            TranscriptSegment(
                start_seconds=float(item.start),
                end_seconds=float(item.end),
                text=item.text.strip(),
            )
            for item in raw_segments
        ]
        return {
            "language": getattr(info, "language", language),
            "segments": segments,
            "full_text": " ".join(seg.text for seg in segments).strip(),
        }
    except Exception:
        return {"language": language, "segments": [], "full_text": ""}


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
