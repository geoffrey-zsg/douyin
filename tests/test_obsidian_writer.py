import os
import tempfile
import pytest
from datetime import date
from services.obsidian_writer import save_transcript, append_ai_result


def test_save_transcript_creates_file():
    with tempfile.TemporaryDirectory() as vault:
        save_transcript(vault, "https://www.douyin.com/video/123456", "这是文案", date(2026, 2, 21))
        note_path = os.path.join(vault, "2026-02-21-123456.md")
        assert os.path.exists(note_path)
        with open(note_path, encoding="utf-8") as f:
            content = f.read()
        assert "这是文案" in content
        assert "source: https://www.douyin.com/video/123456" in content
        assert "date: 2026-02-21" in content
        assert "# 原始文案" in content


def test_save_transcript_overwrites_existing():
    with tempfile.TemporaryDirectory() as vault:
        save_transcript(vault, "https://www.douyin.com/video/123456", "旧文案", date(2026, 2, 21))
        save_transcript(vault, "https://www.douyin.com/video/123456", "新文案", date(2026, 2, 21))
        with open(os.path.join(vault, "2026-02-21-123456.md"), encoding="utf-8") as f:
            content = f.read()
        assert "新文案" in content
        assert "旧文案" not in content


def test_save_transcript_raises_when_vault_missing():
    with pytest.raises(FileNotFoundError, match="vault"):
        save_transcript("/nonexistent/vault/path", "https://www.douyin.com/video/123456", "文案")


def test_append_ai_result_adds_section():
    with tempfile.TemporaryDirectory() as vault:
        save_transcript(vault, "https://www.douyin.com/video/123456", "文案", date(2026, 2, 21))
        append_ai_result(
            vault,
            "https://www.douyin.com/video/123456",
            "这是AI总结内容",
            "summarize",
            "Claude Sonnet 4.6",
            date(2026, 2, 21),
        )
        with open(os.path.join(vault, "2026-02-21-123456.md"), encoding="utf-8") as f:
            content = f.read()
        assert "这是AI总结内容" in content
        assert "Claude Sonnet 4.6" in content
        assert "总结要点" in content


def test_append_ai_result_multiple_times():
    with tempfile.TemporaryDirectory() as vault:
        save_transcript(vault, "https://www.douyin.com/video/123456", "文案", date(2026, 2, 21))
        append_ai_result(vault, "https://www.douyin.com/video/123456", "总结结果", "summarize", "Claude Sonnet 4.6", date(2026, 2, 21))
        append_ai_result(vault, "https://www.douyin.com/video/123456", "改写结果", "rewrite", "DeepSeek V3", date(2026, 2, 21))
        with open(os.path.join(vault, "2026-02-21-123456.md"), encoding="utf-8") as f:
            content = f.read()
        assert "总结结果" in content
        assert "改写结果" in content
        assert "DeepSeek V3" in content


def test_append_ai_result_raises_when_vault_missing():
    with pytest.raises(FileNotFoundError, match="vault"):
        append_ai_result("/nonexistent/path", "https://www.douyin.com/video/123456", "AI结果", "summarize", "Claude")


def test_video_id_extracted_from_short_url():
    with tempfile.TemporaryDirectory() as vault:
        save_transcript(vault, "https://v.douyin.com/iMxxABCD/", "文案", date(2026, 2, 21))
        note_path = os.path.join(vault, "2026-02-21-iMxxABCD.md")
        assert os.path.exists(note_path)


def test_append_ai_result_raises_when_note_not_created():
    with tempfile.TemporaryDirectory() as vault:
        with pytest.raises(FileNotFoundError):
            append_ai_result(vault, "https://www.douyin.com/video/123456", "AI结果", "summarize", "Claude")
