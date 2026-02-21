import tempfile
import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient
from app import app

client = TestClient(app)


def test_obsidian_save_requires_video_url():
    response = client.post("/api/obsidian/save", json={"transcript": "文案"})
    assert response.status_code == 422


def test_obsidian_save_requires_transcript():
    response = client.post("/api/obsidian/save", json={"video_url": "https://www.douyin.com/video/123"})
    assert response.status_code == 422


def test_obsidian_save_transcript_calls_save_transcript():
    with tempfile.TemporaryDirectory() as vault:
        with patch("app.load_config", return_value={"obsidian": {"vault_path": vault}}):
            response = client.post("/api/obsidian/save", json={
                "video_url": "https://www.douyin.com/video/123456",
                "transcript": "测试文案",
            })
            assert response.status_code == 200
            assert response.json() == {"ok": True}


def test_obsidian_save_ai_result_calls_append():
    with tempfile.TemporaryDirectory() as vault:
        with patch("app.load_config", return_value={"obsidian": {"vault_path": vault}}):
            # First create the note
            client.post("/api/obsidian/save", json={
                "video_url": "https://www.douyin.com/video/123456",
                "transcript": "测试文案",
            })
            # Then append AI result
            response = client.post("/api/obsidian/save", json={
                "video_url": "https://www.douyin.com/video/123456",
                "transcript": "测试文案",
                "ai_result": "AI总结内容",
                "action": "summarize",
                "model_name": "Claude Sonnet 4.6",
            })
            assert response.status_code == 200
            assert response.json() == {"ok": True}


def test_obsidian_save_returns_500_when_vault_missing():
    with patch("app.load_config", return_value={"obsidian": {"vault_path": "/nonexistent/vault"}}):
        response = client.post("/api/obsidian/save", json={
            "video_url": "https://www.douyin.com/video/123456",
            "transcript": "文案",
        })
        assert response.status_code == 500


def test_obsidian_save_returns_500_when_vault_not_configured():
    with patch("app.load_config", return_value={}):
        response = client.post("/api/obsidian/save", json={
            "video_url": "https://www.douyin.com/video/123456",
            "transcript": "文案",
        })
        assert response.status_code == 500
