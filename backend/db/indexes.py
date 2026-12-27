"""MongoDB indexes and Qdrant collection setup."""

from typing import Any

from db.collections import CHATS, CHUNKS, FRAMES, JOBS, SUMMARIES, TRANSCRIPTS, VIDEOS
from db.mongodb import get_database
from db.qdrant import ensure_collection

STANDARD_INDEXES: dict[str, list[dict[str, Any]]] = {
    VIDEOS: [{"keys": [("created_at", -1)], "name": "videos_created_at"}],
    JOBS: [
        {"keys": [("video_id", 1)], "name": "jobs_video_id", "unique": True},
        {"keys": [("status", 1), ("stage", 1)], "name": "jobs_status_stage"},
    ],
    TRANSCRIPTS: [{"keys": [("video_id", 1)], "name": "transcripts_video_id", "unique": True}],
    FRAMES: [{"keys": [("video_id", 1), ("timestamp_seconds", 1)], "name": "frames_video_time"}],
    CHUNKS: [
        {"keys": [("video_id", 1), ("kind", 1)], "name": "chunks_video_kind"},
        {"keys": [("video_id", 1), ("start_seconds", 1)], "name": "chunks_video_time"},
    ],
    SUMMARIES: [{"keys": [("video_id", 1)], "name": "summaries_video_id", "unique": True}],
    CHATS: [{"keys": [("video_id", 1)], "name": "chats_video_id", "unique": True}],
}


def ensure_indexes() -> None:
    """Create MongoDB indexes and the Qdrant vector collection."""
    db = get_database()
    for collection_name, indexes in STANDARD_INDEXES.items():
        collection = db[collection_name]
        for index in indexes:
            collection.create_index(
                index["keys"],
                name=index["name"],
                unique=index.get("unique", False),
            )
    ensure_collection()
