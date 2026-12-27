"""Lead agent: decide how to answer a question."""

from agents.state import QAState


def lead_agent(state: QAState) -> QAState:
    """Search both speech and visual evidence, including any attached screenshot."""
    if state.get("screenshot_path") or state.get("screenshot_base64"):
        state["route"] = "screenshot"
    else:
        state["route"] = "both"
    return state
