import pytest
from unittest.mock import patch, MagicMock, mock_open
from services.transcriber import transcribe_audio


def test_transcribe_audio_returns_string():
    mock_response = MagicMock()
    mock_response.text = "这是一段测试文案内容"

    mock_asr_config = {
        "base_url": "https://api.siliconflow.cn/v1",
        "model": "FunAudioLLM/SenseVoiceSmall",
    }

    with patch("services.transcriber.openai.OpenAI") as mock_client_class, \
         patch("services.transcriber._load_asr_config", return_value=mock_asr_config), \
         patch("builtins.open", mock_open(read_data=b"fake audio data")):
        mock_client = MagicMock()
        mock_client.audio.transcriptions.create = MagicMock(return_value=mock_response)
        mock_client_class.return_value = mock_client

        result = transcribe_audio("/fake/path/audio.mp3", api_key="test-key")
        assert isinstance(result, str)
        assert len(result) > 0


def test_transcribe_audio_raises_on_missing_key():
    with pytest.raises(ValueError, match="SiliconFlow API key"):
        transcribe_audio("/fake/path/audio.mp3", api_key="")
