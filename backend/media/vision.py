"""Describe video frames and read visible text with a vision model."""

from __future__ import annotations

import base64
import json
import subprocess
from pathlib import Path

import httpx

from api.config import get_settings
from media.llm import ollama_chat

VISION_PROMPT = (
    "Look carefully at this image. Transcribe all text in the image exactly, including headings, "
    "printed text, and handwriting. Preserve the original language. "
    "Also describe only what you can actually see. Do not invent details.\n\n"
    "Use this format:\n"
    "DESCRIPTION: <a brief description of the image>\n"
    "VISIBLE TEXT:\n"
    "<all readable text, or NONE if there is no text>"
)


def _prepare_image(data: bytes) -> bytes:
    """Normalize an image to JPEG while keeping enough detail to read text."""
    result = subprocess.run(
        [
            "ffmpeg", "-v", "error", "-i", "pipe:0",
            "-frames:v", "1",
            "-vf",
            "scale='if(gte(iw,ih),min(1600,iw),-2)':'if(gte(iw,ih),-2,min(1600,ih))'",
            "-q:v", "2", "-f", "image2pipe", "-vcodec", "mjpeg", "pipe:1",
        ],
        input=data,
        capture_output=True,
        check=True,
    )
    if not result.stdout:
        raise RuntimeError("Could not decode the image for visual analysis")
    return result.stdout


def parse_json_object(raw: str) -> dict | None:
    text = raw.strip()
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        return None
    try:
        data = json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def _as_text(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, list):
        return "\n".join(_as_text(item) for item in value).strip()
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False)
    return str(value).strip()


def describe_image(path: str | Path) -> dict[str, str]:
    """Return a description and the text visible in an image."""
    settings = get_settings()
    provider = settings.resolved_vision_provider
    if provider == "disabled":
        raise RuntimeError("Visual analysis is disabled")

    encoded = base64.b64encode(_prepare_image(Path(path).read_bytes())).decode("ascii")
    if provider == "openai":
        if not settings.openai_api_key:
            raise RuntimeError("VISION_PROVIDER=openai requires OPENAI_API_KEY")
        model = settings.openai_vision_model
        response = httpx.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {settings.openai_api_key}"},
            json={
                "model": model,
                "temperature": 0.1,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": VISION_PROMPT},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{encoded}",
                                    "detail": "high",
                                },
                            },
                        ],
                    }
                ],
            },
            timeout=settings.vision_timeout_seconds,
        )
        response.raise_for_status()
        raw = (response.json()["choices"][0]["message"]["content"] or "").strip()
    else:
        model = settings.ollama_vision_model
        raw = ollama_chat("", VISION_PROMPT, model=model, images=[encoded])

    if not raw:
        raise RuntimeError(f"Vision model {model} returned an empty description")
    parsed = parse_json_object(raw)
    if parsed is None:
        import re

        match = re.search(
            r"(?is)^\s*(?:\*\*)?DESCRIPTION\s*:(?:\*\*)?\s*(.*?)"
            r"(?:\*\*)?VISIBLE TEXT\s*:(?:\*\*)?\s*(.*)$",
            raw,
        )
        if match:
            description = match.group(1).strip().removesuffix("**").strip()
            visible_text = match.group(2).strip()
            if visible_text.strip(" .").upper() == "NONE":
                visible_text = ""
            return {
                "description": description,
                "visible_text": visible_text,
                "vision_model": model,
            }
    if parsed is None:
        return {"description": raw, "visible_text": "", "vision_model": model}
    description = _as_text(parsed.get("description"))
    visible_text = _as_text(parsed.get("visible_text"))
    if not description and not visible_text:
        raise RuntimeError(f"Vision model {model} returned an empty description")
    return {"description": description, "visible_text": visible_text, "vision_model": model}


def frame_signature(path: str | Path) -> bytes:
    """Read a grayscale thumbnail used to detect nearly identical frames."""
    result = subprocess.run(
        [
            "ffmpeg", "-v", "error", "-i", str(path),
            "-frames:v", "1", "-vf", "scale=320:180",
            "-pix_fmt", "gray", "-f", "rawvideo", "pipe:1",
        ],
        capture_output=True,
        check=True,
    )
    return result.stdout


def nearly_identical(first: bytes, second: bytes) -> bool:
    """Reuse descriptions only when frames differ very little."""
    if not first or len(first) != len(second):
        return False
    if first == second:
        return True
    changed = 0
    # A small amount of new handwriting should still trigger a new description.
    limit = max(2, len(first) // 2000)
    for a, b in zip(first, second):
        if abs(a - b) > 12:
            changed += 1
            if changed > limit:
                return False
    return True


def select_evenly(items: list, limit: int) -> list:
    """Select items across the whole list, including the first and last."""
    if limit <= 0:
        return []
    if len(items) <= limit:
        return list(items)
    if limit == 1:
        return [items[0]]
    return [items[round(i * (len(items) - 1) / (limit - 1))] for i in range(limit)]
