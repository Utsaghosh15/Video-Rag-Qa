"""Visual search agent: retrieve relevant frames."""

from agents.state import EvidenceItem, QAState
from db.repositories.chunks import get_chunk
from db.repositories.embeddings import vector_search
from api.config import get_settings
from db.repositories.frames import get_frame, get_frames_near
from media.llm import embed_query
from media.vision import describe_image


def visual_search_agent(state: QAState) -> QAState:
    """Retrieve frames relevant to the question or screenshot."""
    query = state.get("question") or "what is on screen"
    screenshot_path = state.get("screenshot_path")
    if screenshot_path and get_settings().resolved_vision_provider != "disabled":
        if not state.get("screenshot_description"):
            image = describe_image(screenshot_path)
            description = image["description"]
            if image["visible_text"]:
                description += "\nVisible text: " + image["visible_text"]
            state["screenshot_description"] = description
        query += "\n" + state.get("screenshot_description", "")
    vector = embed_query(query)
    hits = vector_search(state["video_id"], vector, kind="frame", limit=4)
    evidence: list[EvidenceItem] = []
    for hit in hits:
        chunk = get_chunk(hit.id)
        timestamp = float(
            (chunk.start_seconds if chunk and chunk.start_seconds is not None else hit.timestamp_seconds)
            or 0.0
        )
        frame = get_frame(chunk.source_id) if chunk and chunk.source_id else None
        frames = [frame] if frame and frame.video_id == state["video_id"] else get_frames_near(
            state["video_id"], timestamp, 1.0
        )
        evidence.append(
            {
                "source": "frame",
                "text": (chunk.text if chunk else hit.text) or "",
                "start_seconds": timestamp,
                "frame_path": frames[0].path if frames else "",
            }
        )
    state["visual_hits"] = evidence
    return state
