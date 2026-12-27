"""Shared pytest fixtures."""

import pytest
from fastapi.testclient import TestClient

from api.main import app


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def sample_video_id() -> str:
    return "video_test_001"
