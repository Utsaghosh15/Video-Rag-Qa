"""Question-answering route."""

import base64
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from starlette.concurrency import run_in_threadpool

from agents.graph import run_qa_graph
from api.schemas.ask import AskRequest, AskResponse
from db.repositories.chats import append_message, get_or_create_thread
from db.repositories.videos import get_video
from models.chat import ChatMessageDocument, ChatThreadDocument
from storage.files import get_storage

router = APIRouter()


def _require_ready(video_id: str) -> None:
    video = get_video(video_id)
    if video is None:
        raise HTTPException(status_code=404, detail="Video not found")
    if not video.indexed or video.status != "ready":
        raise HTTPException(
            status_code=409,
            detail="Approve the summary and wait for Qdrant indexing before chatting",
        )


def _save_turns(video_id: str, question: str, result: AskResponse, screenshot_path: str | None) -> None:
    now = datetime.now(timezone.utc)
    append_message(
        video_id,
        ChatMessageDocument(
            role="user",
            content=question,
            screenshot_path=screenshot_path,
            created_at=now,
        ),
    )
    append_message(
        video_id,
        ChatMessageDocument(
            role="assistant",
            content=result.answer,
            timestamps=result.timestamps,
            created_at=datetime.now(timezone.utc),
        ),
    )


async def _answer(video_id: str, question: str, **kwargs) -> AskResponse:
    try:
        return await run_in_threadpool(run_qa_graph, video_id, question, **kwargs)
    except Exception as exc:
        logging.getLogger(__name__).exception("Question answering failed")
        raise HTTPException(status_code=502, detail=f"Could not answer the question: {exc}") from exc


@router.post("/ask", response_model=AskResponse)
async def ask_question(payload: AskRequest) -> AskResponse:
    """Answer a question about an approved, indexed video."""
    _require_ready(payload.video_id)
    screenshot_path = None
    if payload.screenshot_base64:
        raw = base64.b64decode(payload.screenshot_base64)
        path = get_storage().screenshot_path(payload.video_id)
        path.write_bytes(raw)
        screenshot_path = str(path)
    result = await _answer(
        payload.video_id,
        payload.question,
        screenshot_path=screenshot_path,
        screenshot_base64=payload.screenshot_base64,
    )
    _save_turns(payload.video_id, payload.question, result, screenshot_path)
    return result


@router.post("/ask/multipart", response_model=AskResponse)
async def ask_question_multipart(
    video_id: str = Form(...),
    question: str = Form(...),
    screenshot: UploadFile | None = File(default=None),
) -> AskResponse:
    """Answer a question with an optional screenshot file attachment."""
    _require_ready(video_id)
    screenshot_path = None
    encoded = None
    if screenshot is not None:
        data = await screenshot.read()
        path = get_storage().screenshot_path(video_id)
        path.write_bytes(data)
        screenshot_path = str(path)
        encoded = base64.b64encode(data).decode("ascii")
    result = await _answer(
        video_id,
        question,
        screenshot_path=screenshot_path,
        screenshot_base64=encoded,
    )
    _save_turns(video_id, question, result, screenshot_path)
    return result


@router.get("/chat/{video_id}", response_model=ChatThreadDocument)
async def get_chat(video_id: str) -> ChatThreadDocument:
    """Return saved chat history for a video."""
    if get_video(video_id) is None:
        raise HTTPException(status_code=404, detail="Video not found")
    return get_or_create_thread(video_id)
