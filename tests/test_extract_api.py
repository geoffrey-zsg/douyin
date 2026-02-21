import pytest
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient
from app import app

client = TestClient(app)


def test_extract_requires_url():
    response = client.post("/api/extract", json={})
    assert response.status_code == 422  # validation error


def test_extract_requires_api_key():
    with patch.dict("os.environ", {"SILICONFLOW_API_KEY": ""}):
        response = client.post("/api/extract", json={
            "url": "https://www.douyin.com/video/123",
            "siliconflow_api_key": ""
        })
    assert response.status_code == 400
    assert "api_key" in response.json()["detail"].lower()


def test_extract_success():
    with patch("app.extract_audio", new=AsyncMock(return_value="/tmp/test.mp3")), \
         patch("app.transcribe_audio", return_value="测试文案内容"), \
         patch("os.path.exists", return_value=False):
        response = client.post("/api/extract", json={
            "url": "https://www.douyin.com/video/123",
            "siliconflow_api_key": "test-key"
        })
    assert response.status_code == 200
    assert response.json()["transcript"] == "测试文案内容"
