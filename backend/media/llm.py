"""Embedding and chat helpers. Uses OpenAI when a key is configured."""

from __future__ import annotations

import hashlib
import math
from typing import Any

import httpx

from api.config import get_settings


def _headers() -> dict[str, str]:
    settings = get_settings()
    return {
        "Authorization": f"Bearer {settings.openai_api_key}",
        "Content-Type": "application/json",
    }


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Return one embedding vector per input string."""
    settings = get_settings()
    if settings.openai_api_key:
        response = httpx.post(
            "https://api.openai.com/v1/embeddings",
            headers=_headers(),
            json={"model": settings.embedding_model, "input": texts},
            timeout=60.0,
        )
        response.raise_for_status()
        data = response.json()["data"]
        data = sorted(data, key=lambda item: item["index"])
        return [item["embedding"] for item in data]
    return [_hashed_embedding(text, settings.embedding_dimensions) for text in texts]


def embed_query(text: str) -> list[float]:
    """Embed a single query string."""
    return embed_texts([text])[0]


def chat_complete(system: str, user: str) -> str:
    """Return a model completion, or a extractive fallback if no API key is set."""
    settings = get_settings()
    if settings.openai_api_key:
        response = httpx.post(
            "https://api.openai.com/v1/chat/completions",
            headers=_headers(),
            json={
                "model": settings.llm_model,
                "temperature": 0.2,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            },
            timeout=90.0,
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"].strip()
    return user[:1500]


def _hashed_embedding(text: str, dimensions: int) -> list[float]:
    """Build a deterministic local vector when no embedding API key is configured."""
    values: list[float] = []
    seed = text.encode("utf-8")
    counter = 0
    while len(values) < dimensions:
        digest = hashlib.sha256(seed + counter.to_bytes(4, "little")).digest()
        for index in range(0, len(digest), 4):
            raw = int.from_bytes(digest[index : index + 4], "little")
            values.append((raw / 0xFFFFFFFF) * 2 - 1)
            if len(values) >= dimensions:
                break
        counter += 1
    norm = math.sqrt(sum(v * v for v in values)) or 1.0
    return [v / norm for v in values]


def summarize_transcript(full_text: str, segments: list[Any]) -> dict[str, Any]:
    """Create a summary and titled sections from transcript text."""
    if not full_text.strip():
        return {
            "summary": "No speech was detected in this video.",
            "sections": [
                {
                    "title": "No audio",
                    "text": "The video has no usable transcript.",
                    "start_seconds": 0.0,
                    "end_seconds": None,
                }
            ],
        }

    prompt = (
        "Summarize the video transcript. Return JSON with keys "
        "`summary` (string) and `sections` (list of {title, text, start_seconds, end_seconds}). "
        "Use 3 to 6 sections.\n\n"
        f"Transcript:\n{full_text[:12000]}"
    )
    raw = chat_complete(
        "You write concise video summaries grounded only in the transcript.",
        prompt,
    )
    parsed = _try_parse_summary(raw)
    if parsed:
        return parsed

    sections = []
    if segments:
        step = max(1, len(segments) // 4)
        for index in range(0, len(segments), step):
            group = segments[index : index + step]
            sections.append(
                {
                    "title": f"Part {len(sections) + 1}",
                    "text": " ".join(getattr(item, "text", str(item)) for item in group),
                    "start_seconds": getattr(group[0], "start_seconds", None),
                    "end_seconds": getattr(group[-1], "end_seconds", None),
                }
            )
    return {"summary": full_text[:800], "sections": sections}


def _try_parse_summary(raw: str) -> dict[str, Any] | None:
    import json

    text = raw.strip()
    if text.startswith("```"):
        text = text.strip("`")
        text = text.replace("json", "", 1).strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict) or "summary" not in data:
        return None
    return {
        "summary": str(data.get("summary") or ""),
        "sections": list(data.get("sections") or []),
    }
