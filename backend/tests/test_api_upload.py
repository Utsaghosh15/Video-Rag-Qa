"""Upload route tests."""

from fastapi.testclient import TestClient


def test_upload_rejects_missing_file(client: TestClient) -> None:
    response = client.post("/upload")
    assert response.status_code == 422


def test_upload_rejects_unsupported_extension(client: TestClient) -> None:
    response = client.post(
        "/upload",
        files={"file": ("clip.txt", b"not-a-video", "text/plain")},
    )
    assert response.status_code == 415
