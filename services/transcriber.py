import openai
import yaml


def _load_asr_config() -> dict:
    with open("config.yaml", "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    return config["asr"]


def transcribe_audio(audio_path: str, api_key: str) -> str:
    """
    Transcribe audio using SiliconFlow Whisper API.
    Returns the transcript text.
    """
    if not api_key:
        raise ValueError("SiliconFlow API key is required for transcription")

    asr_config = _load_asr_config()

    client = openai.OpenAI(
        api_key=api_key,
        base_url=asr_config["base_url"],
    )

    with open(audio_path, "rb") as audio_file:
        response = client.audio.transcriptions.create(
            model=asr_config["model"],
            file=audio_file,
            response_format="text",
        )

    return response if isinstance(response, str) else response.text
