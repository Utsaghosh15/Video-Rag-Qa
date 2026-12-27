"""Visual search agent: retrieve relevant frames."""

from agents.state import EvidenceItem, QAState
from db.repositories.chunks import get_chunk
from db.repositories.embeddings import vector_search
from db.repositories.frames import get_frames_near
from media.llm import embed_query


def visual_search_agent(state: QAState) -> QAState:
    """Retrieve frames relevant to the question or screenshot."""
    if state.get("route") == "transcript":
        state["visual_hits"] = []
        return state
    query = state.get("question") or "what is on screen"
    vector = embed_query(query)
    hits = vector_search(state["video_id"], vector, kind="frame", limit=4)
    evidence: list[EvidenceItem] = []
    for hit in hits:
        chunk = get_chunk(hit.id)
        timestamp = float(
            (chunk.start_seconds if chunk and chunk.start_seconds is not None else hit.timestamp_seconds)
            or 0.0
        )
        frames = get_frames_near(state["video_id"], timestamp, 1.0)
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
