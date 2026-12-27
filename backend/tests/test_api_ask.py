"""Ask route tests."""

from fastapi.testclient import TestClient


def test_ask_requires_question(client: TestClient, sample_video_id: str) -> None:
    response = client.post("/ask", json={"video_id": sample_video_id})
    assert response.status_code == 422


def test_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
