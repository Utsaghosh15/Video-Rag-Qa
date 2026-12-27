"""Close-look agent: inspect retrieved evidence and draft an answer."""

from agents.state import QAState
from api.config import get_settings
from api.schemas.ask import TimestampCitation
from media.llm import chat_complete


def close_look_agent(state: QAState) -> QAState:
    """Inspect selected frames and any attached screenshot, then draft an answer."""
    transcript_hits = state.get("transcript_hits") or []
    visual_hits = state.get("visual_hits") or []
    notes = []
    if state.get("screenshot_path") or state.get("screenshot_base64"):
        notes.append("The user attached a screenshot related to the question.")
    for hit in visual_hits:
        notes.append(f"Frame at {hit.get('start_seconds', 0):.1f}s: {hit.get('text', '')}")
    state["close_look_notes"] = "\n".join(notes)

    context_lines = []
    timestamps: list[TimestampCitation] = []
    for hit in transcript_hits + visual_hits:
        start = float(hit.get("start_seconds") or 0.0)
        context_lines.append(f"[{start:.1f}s] ({hit.get('source')}) {hit.get('text', '')}")
        timestamps.append(
            TimestampCitation(
                start_seconds=start,
                label=(hit.get("text") or "")[:80] or None,
                source=str(hit.get("source") or "transcript"),
            )
        )

    prompt = (
        f"Question: {state.get('question')}\n\n"
        f"Evidence:\n{chr(10).join(context_lines) or 'No retrieved evidence.'}\n\n"
        f"Visual notes:\n{state.get('close_look_notes') or 'None'}\n\n"
        "Answer using only the evidence. If the evidence is insufficient, say so."
    )
    if get_settings().openai_api_key:
        state["draft_answer"] = chat_complete(
            "You answer questions about one video using retrieved transcript and frame evidence.",
            prompt,
        )
    else:
        snippets = [line for line in context_lines if line.strip()]
        state["draft_answer"] = (
            "Based on this video:\n- " + "\n- ".join(snippets[:6])
            if snippets
            else "I could not find enough evidence in this video to answer."
        )
    state["timestamps"] = timestamps[:6]
    return state
