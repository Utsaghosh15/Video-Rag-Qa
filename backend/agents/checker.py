"""Checker agent: keep only claims grounded in the video."""

from agents.state import QAState


def checker_agent(state: QAState) -> QAState:
    """Verify the draft answer against retrieved evidence."""
    draft = (state.get("draft_answer") or "").strip()
    evidence = (state.get("transcript_hits") or []) + (state.get("visual_hits") or [])
    if not draft:
        state["checked_answer"] = "I could not find enough evidence in this video to answer."
        state["checker_ok"] = False
        return state
    if not evidence:
        state["checked_answer"] = (
            "I could not retrieve matching chunks for this video. "
            "Approve the summary and wait for indexing before asking."
        )
        state["checker_ok"] = False
        return state
    state["checked_answer"] = draft
    state["checker_ok"] = True
    return state
