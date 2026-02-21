import asyncio
import os
import pytest
from unittest.mock import patch
from services.extractor import extract_audio


def _run(coro):
    return asyncio.run(coro)


def test_extract_audio_falls_back_to_mp4_when_ffmpeg_missing():
    """extract_audio returns an mp4 path when ffmpeg is not installed."""

    async def fake_download(video_url, output_path):
        with open(output_path, "wb") as f:
            f.write(b"fake video data")

    async def run():
        with (
            # Mock the sync subprocess wrapper (what extract_audio actually calls)
            patch(
                "services.extractor._subprocess_get_video_url",
                return_value="https://cdn.example.com/video.mp4",
            ),
            patch(
                "services.extractor._download_video",
                side_effect=fake_download,
            ),
            # Mock the sync ffmpeg wrapper to report failure
            patch(
                "services.extractor._ffmpeg_to_mp3",
                return_value=False,
            ),
        ):
            return await extract_audio("https://www.douyin.com/video/123456789")

    result = _run(run())
    assert isinstance(result, str)
    assert result.endswith(".mp4")

    if os.path.exists(result):
        os.unlink(result)
        try:
            os.rmdir(os.path.dirname(result))
        except OSError:
            pass


def test_extract_audio_raises_when_browser_finds_no_url():
    """extract_audio raises RuntimeError when the subprocess cannot find a video URL."""

    async def run():
        with patch(
            "services.extractor._subprocess_get_video_url",
            side_effect=RuntimeError("无法从抖音页面提取视频地址"),
        ):
            return await extract_audio("https://www.douyin.com/video/123456789")

    with pytest.raises(RuntimeError, match="无法从抖音页面提取视频地址"):
        _run(run())
