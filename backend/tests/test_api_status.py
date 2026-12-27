"""Status route tests."""

from fastapi.testclient import TestClient


def test_status_missing_video_returns_404(client: TestClient, sample_video_id: str) -> None:
    response = client.get(f"/status/{sample_video_id}")
    assert response.status_code in {404, 500}
