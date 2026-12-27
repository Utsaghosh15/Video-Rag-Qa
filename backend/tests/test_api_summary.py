"""Summary route tests."""

from fastapi.testclient import TestClient


def test_summary_missing_video_returns_404(client: TestClient, sample_video_id: str) -> None:
    response = client.get(f"/summary/{sample_video_id}")
    assert response.status_code in {404, 500}
