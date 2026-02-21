import pytest
from unittest.mock import patch, MagicMock
from services.extractor import extract_audio


def test_extract_audio_returns_path_string():
    """extract_audio should return a file path string."""
    with patch("services.extractor.yt_dlp.YoutubeDL") as mock_ydl_class:
        mock_ydl = MagicMock()
        mock_ydl.__enter__ = MagicMock(return_value=mock_ydl)
        mock_ydl.__exit__ = MagicMock(return_value=False)
        mock_ydl.extract_info = MagicMock(return_value={"title": "test"})
        mock_ydl_class.return_value = mock_ydl

        import tempfile, os
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
            tmp_path = f.name

        with patch("services.extractor.glob.glob", return_value=[tmp_path]):
            result = extract_audio("https://www.douyin.com/video/123")
            assert isinstance(result, str)
            assert result.endswith(".mp3") or result.endswith(".m4a") or result.endswith(".webm")

        os.unlink(tmp_path)
