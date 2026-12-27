"""Build RAG chunks after the user approves a summary."""

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from api.config import get_settings
from db.repositories.chunks import replace_chunks
from db.repositories.frames import list_frames
from db.repositories.summaries import get_summary
from db.repositories.transcripts import get_transcript
from media.llm import frame_content
from media.vision import select_evenly
from models.chunk import ChunkDocument
from workers.celery_app import celery_app
from workers.progress import mark_failed, mark_stage


def build_chunks(video_id: str) -> list[ChunkDocument]:
    """Create transcript, summary, and frame chunks, enforcing the per-video cap."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    chunks: list[ChunkDocument] = []

    transcript = get_transcript(video_id)
    if transcript and transcript.segments:
        window = settings.chunk_target_seconds
        overlap = settings.chunk_overlap_seconds
        start = transcript.segments[0].start_seconds
        bucket: list[str] = []
        bucket_start = start
        bucket_end = start
        for segment in transcript.segments:
            if bucket and segment.end_seconds - bucket_start >= window:
                chunks.append(
                    ChunkDocument(
                        _id=str(uuid4()),
                        video_id=video_id,
                        kind="transcript",
                        text=" ".join(bucket).strip(),
                        start_seconds=bucket_start,
                        end_seconds=bucket_end,
                        created_at=now,
                    )
                )
                bucket_start = max(segment.start_seconds - overlap, bucket_end - overlap)
                bucket = []
            bucket.append(segment.text)
            bucket_end = segment.end_seconds
        if bucket:
            chunks.append(
                ChunkDocument(
                    _id=str(uuid4()),
                    video_id=video_id,
                    kind="transcript",
                    text=" ".join(bucket).strip(),
                    start_seconds=bucket_start,
                    end_seconds=bucket_end,
                    created_at=now,
                )
            )
    elif transcript and transcript.full_text:
        chunks.append(
            ChunkDocument(
                _id=str(uuid4()),
                video_id=video_id,
                kind="transcript",
                text=transcript.full_text,
                start_seconds=0.0,
                created_at=now,
            )
        )

    summary = get_summary(video_id)
    if summary:
        chunks.append(
            ChunkDocument(
                _id=str(uuid4()),
                video_id=video_id,
                kind="summary",
                text=summary.summary,
                start_seconds=0.0,
                source_id=summary.id,
                created_at=now,
            )
        )
        for section in summary.sections:
            chunks.append(
                ChunkDocument(
                    _id=str(uuid4()),
                    video_id=video_id,
                    kind="summary",
                    text=f"{section.title}: {section.text}",
                    start_seconds=section.start_seconds,
                    end_seconds=section.end_seconds,
                    source_id=summary.id,
                    created_at=now,
                )
            )

    transcript_text = transcript.full_text if transcript else ""
    frames = list_frames(video_id)
    has_descriptions = any(frame_content(frame) for frame in frames)
    for index, frame in enumerate(frames):
        visual = frame_content(frame)
        if has_descriptions and (not visual or frame.duplicate_of):
            continue
        nearby = ""
        if transcript:
            nearby = " ".join(
                segment.text
                for segment in transcript.segments
                if abs(segment.start_seconds - frame.timestamp_seconds) <= 8
            )
        end = frame.timestamp_seconds
        if visual:
            following = index + 1
            while following < len(frames):
                next_frame = frames[following]
                if next_frame.duplicate_of == frame.id:
                    end = next_frame.timestamp_seconds
                elif frame_content(next_frame):
                    break
                following += 1
        chunks.append(
            ChunkDocument(
                _id=str(uuid4()),
                video_id=video_id,
                kind="frame",
                text=visual or nearby or f"Frame at {frame.timestamp_seconds:.1f}s. {transcript_text[:240]}",
                start_seconds=frame.timestamp_seconds,
                end_seconds=end,
                source_id=frame.id,
                created_at=now,
            )
        )

    if len(chunks) > settings.max_chunks_per_video:
        chunks = _limit_chunks(chunks, settings.max_chunks_per_video)
    return chunks


def _limit_chunks(chunks: list[ChunkDocument], limit: int) -> list[ChunkDocument]:
    """Keep chunks from every source, distributed across the video."""
    if limit <= 0:
        return []
    groups = {
        kind: [chunk for chunk in chunks if chunk.kind == kind]
        for kind in ("summary", "transcript", "frame")
    }
    counts = {kind: 0 for kind in groups}
    remaining = limit
    # Preserve the overall summary first, then share the remaining space.
    if groups["summary"]:
        counts["summary"] = 1
        remaining -= 1
    while remaining > 0:
        progressed = False
        for kind in ("transcript", "frame", "summary"):
            if remaining > 0 and counts[kind] < len(groups[kind]):
                counts[kind] += 1
                remaining -= 1
                progressed = True
        if not progressed:
            break

    selected: set[str] = set()
    for kind, group in groups.items():
        count = counts[kind]
        if kind == "summary":
            chosen = group[:count]
        else:
            chosen = select_evenly(group, count)
        selected.update(chunk.id for chunk in chosen)
    return [chunk for chunk in chunks if chunk.id in selected]


@celery_app.task(name="workers.chunk.chunk_video")
def chunk_video(previous: dict[str, Any] | str) -> dict[str, Any]:
    """Persist RAG chunks for an approved video."""
    payload = previous if isinstance(previous, dict) else {"video_id": previous}
    video_id = payload["video_id"]
    mark_stage(video_id, "chunk", 0.9, status="indexing")
    try:
        chunks = build_chunks(video_id)
        replace_chunks(video_id, chunks)
    except Exception as exc:
        mark_failed(video_id, str(exc))
        raise
    payload["chunk_count"] = len(chunks)
    return payload
