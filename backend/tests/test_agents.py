"""Agent routing tests."""

from agents.graph import initial_qa_state
from agents.lead import lead_agent


def test_lead_routes_to_speech_and_visuals_by_default() -> None:
    state = lead_agent(initial_qa_state("video_test_001", "What did the speaker say?"))
    assert state["route"] == "both"


def test_lead_routes_visual_questions() -> None:
    state = lead_agent(initial_qa_state("video_test_001", "What is on screen?"))
    assert state["route"] == "both"


def test_lead_routes_screenshot() -> None:
    state = initial_qa_state("video_test_001", "What is this?", screenshot_base64="abc")
    state = lead_agent(state)
    assert state["route"] == "screenshot"
