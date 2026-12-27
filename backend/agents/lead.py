"""Lead agent: decide how to answer a question."""

from agents.state import QAState

VISUAL_HINTS = ("see", "look", "screen", "frame", "slide", "visual", "image", "shown", "display")


def lead_agent(state: QAState) -> QAState:
    """Choose transcript, visual, both, or screenshot routing."""
    question = (state.get("question") or "").lower()
    if state.get("screenshot_path") or state.get("screenshot_base64"):
        route = "screenshot"
    elif any(hint in question for hint in VISUAL_HINTS):
        route = "both"
    else:
        route = "transcript"
    state["route"] = route
    return state
