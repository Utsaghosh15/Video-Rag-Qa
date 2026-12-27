"""Chat repository."""

from datetime import datetime, timezone
from uuid import uuid4

from db.collections import CHATS
from db.mongodb import get_database
from models.chat import ChatMessageDocument, ChatThreadDocument


def _col():
    return get_database()[CHATS]


def get_or_create_thread(video_id: str) -> ChatThreadDocument:
    """Return the chat thread for a video, creating it if needed."""
    raw = _col().find_one({"video_id": video_id})
    if raw:
        return ChatThreadDocument.model_validate(raw)
    now = datetime.now(timezone.utc)
    thread = ChatThreadDocument(
        _id=str(uuid4()),
        video_id=video_id,
        messages=[],
        created_at=now,
        updated_at=now,
    )
    _col().insert_one(thread.model_dump(by_alias=True))
    return thread


def append_message(video_id: str, message: ChatMessageDocument) -> ChatThreadDocument:
    """Append a chat message to the video thread."""
    get_or_create_thread(video_id)
    _col().update_one(
        {"video_id": video_id},
        {
            "$push": {"messages": message.model_dump()},
            "$set": {"updated_at": datetime.now(timezone.utc)},
        },
    )
    raw = _col().find_one({"video_id": video_id})
    return ChatThreadDocument.model_validate(raw)
