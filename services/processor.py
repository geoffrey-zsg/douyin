import os
import yaml
from typing import Generator


def _load_config() -> dict:
    with open("config.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def get_model_config(model_id: str) -> dict:
    config = _load_config()
    for model in config["models"]:
        if model["id"] == model_id:
            return model
    raise ValueError(f"Model not found: {model_id}")


def build_prompt(action: str, transcript: str, custom_prompt: str = "") -> str:
    if action == "custom" and custom_prompt:
        return custom_prompt.replace("{transcript}", transcript)

    config = _load_config()
    prompts = config.get("prompts", {})

    templates = {
        "summarize": prompts.get(
            "summarize",
            "请对以下视频文案进行总结，提炼核心观点，用简洁的语言输出3-5个要点：\n\n{transcript}"
        ),
        "rewrite": prompts.get(
            "rewrite",
            "请对以下视频文案进行改写，保持核心意思不变，但使表达更加流畅自然、吸引人：\n\n{transcript}"
        ),
        "recreate": prompts.get(
            "recreate",
            "请基于以下视频文案的主题和核心观点，创作一篇全新的短视频脚本，要有吸引人的开头、清晰的逻辑和有力的结尾：\n\n{transcript}"
        ),
    }

    template = templates.get(action, templates["summarize"])
    return template.replace("{transcript}", transcript)


def stream_ai_response(
    model_id: str,
    transcript: str,
    action: str,
    custom_prompt: str = "",
    api_keys: dict = None,
) -> Generator[str, None, None]:
    """
    Stream AI response using LiteLLM.
    api_keys: dict mapping env var names to values, e.g. {"ANTHROPIC_API_KEY": "sk-..."}
    """
    import litellm

    # Save previous env values and set new ones
    old_env = {}
    if api_keys:
        for key, value in api_keys.items():
            if value:
                old_env[key] = os.environ.get(key)
                os.environ[key] = value

    try:
        config = _load_config()
        generation = config.get("generation", {})

        model_config = get_model_config(model_id)
        litellm_model = model_config["litellm_model"]
        api_base = model_config.get("api_base")

        prompt = build_prompt(action, transcript, custom_prompt)

        kwargs = {
            "model": litellm_model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": True,
            "temperature": generation.get("temperature", 0.7),
            "max_tokens": generation.get("max_tokens", 2048),
        }
        if api_base:
            kwargs["api_base"] = api_base

        response = litellm.completion(**kwargs)

        for chunk in response:
            delta = chunk.choices[0].delta
            if delta.content:
                yield delta.content
    finally:
        # Restore previous env values
        for key, old_value in old_env.items():
            if old_value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = old_value
