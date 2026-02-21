import pytest
from unittest.mock import patch, MagicMock
from services.processor import build_prompt, get_model_config


def test_build_prompt_summarize():
    result = build_prompt("summarize", "这是测试文案")
    assert "总结" in result or "要点" in result
    assert "这是测试文案" in result


def test_build_prompt_rewrite():
    result = build_prompt("rewrite", "这是测试文案")
    assert "改写" in result
    assert "这是测试文案" in result


def test_build_prompt_recreate():
    result = build_prompt("recreate", "这是测试文案")
    assert "创作" in result or "脚本" in result
    assert "这是测试文案" in result


def test_build_prompt_custom():
    result = build_prompt("custom", "这是测试文案", custom_prompt="请帮我翻译：{transcript}")
    assert result == "请帮我翻译：这是测试文案"


def test_get_model_config_valid():
    config = get_model_config("claude-sonnet-4-6")
    assert config["litellm_model"] == "claude-sonnet-4-6"


def test_get_model_config_invalid():
    with pytest.raises(ValueError, match="Model not found"):
        get_model_config("nonexistent-model")
