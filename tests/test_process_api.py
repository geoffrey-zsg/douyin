import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient
from app import app

client = TestClient(app)


def test_process_requires_transcript():
    response = client.post("/api/process", json={
        "model_id": "claude-sonnet-4-6",
        "action": "summarize",
    })
    assert response.status_code == 422


def test_process_requires_model_id():
    response = client.post("/api/process", json={
        "transcript": "测试文案",
        "action": "summarize",
    })
    assert response.status_code == 422


def test_process_streams_response():
    def fake_stream(*args, **kwargs):
        yield "这是"
        yield "测试输出"

    with patch("app.stream_ai_response", side_effect=fake_stream):
        with client.stream("POST", "/api/process", json={
            "model_id": "claude-sonnet-4-6",
            "transcript": "测试文案",
            "action": "summarize",
            "api_keys": {},
        }) as response:
            assert response.status_code == 200
            content = b"".join(response.iter_bytes())
            assert b"data:" in content
