"""Read visible text from video frames."""

from __future__ import annotations

import logging
import platform
import re
import shutil
import subprocess
from pathlib import Path

logger = logging.getLogger(__name__)


def read_text(path: str | Path) -> str:
    """Return text found in an image using Apple Vision or Tesseract."""
    image = Path(path)
    if not image.is_file():
        return ""
    if platform.system() == "Darwin":
        try:
            return _read_text_apple(image)
        except Exception:
            logger.warning("Apple Vision text recognition failed for %s", image, exc_info=True)
    if shutil.which("tesseract"):
        try:
            return _read_text_tesseract(image)
        except Exception:
            logger.warning("Tesseract text recognition failed for %s", image, exc_info=True)
    return ""


def normalize_text(text: str) -> str:
    """Normalize OCR text so small recognition differences are ignored."""
    return re.sub(r"\s+", " ", text or "").strip().lower()


def text_changed(previous: str, current: str) -> bool:
    """Return True when newly readable text should trigger visual analysis."""
    previous_text = normalize_text(previous)
    current_text = normalize_text(current)
    if previous_text == current_text:
        return False
    if not current_text:
        # Text disappeared, for example when a slide is cleared.
        return bool(previous_text)
    if not previous_text:
        return True
    previous_tokens = set(previous_text.split())
    current_tokens = set(current_text.split())
    added = current_tokens - previous_tokens
    removed = previous_tokens - current_tokens
    if not added and not removed:
        return False
    # Ignore tiny OCR flicker, but catch a newly written word or equation.
    return len(added) + len(removed) >= 1 and (
        len(" ".join(sorted(added | removed))) >= 3
    )


def _read_text_apple(path: Path) -> str:
    import Vision
    from Foundation import NSURL

    request = Vision.VNRecognizeTextRequest.alloc().init()
    request.setRecognitionLevel_(Vision.VNRequestTextRecognitionLevelAccurate)
    handler = Vision.VNImageRequestHandler.alloc().initWithURL_options_(
        NSURL.fileURLWithPath_(str(path)),
        None,
    )
    success, error = handler.performRequests_error_([request], None)
    if not success:
        raise RuntimeError(str(error) if error else "Apple Vision could not read the image")
    lines = []
    for observation in request.results() or []:
        candidates = observation.topCandidates_(1)
        if candidates:
            text = str(candidates[0].string()).strip()
            if text:
                lines.append(text)
    return "\n".join(lines)


def _read_text_tesseract(path: Path) -> str:
    result = subprocess.run(
        ["tesseract", str(path), "stdout", "--psm", "6"],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()
