"""Transcript agent: search timed speech chunks in Qdrant."""

from agents.state import EvidenceItem, QAState
from db.repositories.chunks import get_chunk
from db.repositories.embeddings import vector_search
from media.llm import embed_query


def transcript_agent(state: QAState) -> QAState:
    """Retrieve transcript evidence relevant to the question."""
    if state.get("route") == "visual":
        state["transcript_hits"] = []
        return state
    vector = embed_query(state.get("question") or "")
    hits = vector_search(state["video_id"], vector, kind="transcript", limit=6)
    summary_hits = vector_search(state["video_id"], vector, kind="summary", limit=3)
    evidence: list[EvidenceItem] = []
    for hit in hits + summary_hits:
        chunk = get_chunk(hit.id)
        evidence.append(
            {
                "source": hit.kind,
                "text": (chunk.text if chunk else hit.text) or "",
                "start_seconds": float(
                    (chunk.start_seconds if chunk and chunk.start_seconds is not None else hit.timestamp_seconds)
                    or 0.0
                ),
            }
        )
    state["transcript_hits"] = evidence
    return state
