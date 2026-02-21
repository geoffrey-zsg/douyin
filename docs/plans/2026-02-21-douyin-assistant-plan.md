# 抖音视频文案助手 Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a local web tool that extracts transcripts from Douyin videos and processes them with multiple AI models for summarization, rewriting, or creative adaptation.

**Architecture:** FastAPI backend serves a single-page HTML frontend. yt-dlp downloads audio-only from Douyin links; SiliconFlow Whisper API transcribes the audio in the cloud. LiteLLM provides a unified interface to Claude, GPT, DeepSeek, Qwen, and Gemini. Streaming responses use Server-Sent Events (SSE).

**Tech Stack:** Python 3.10+, FastAPI, uvicorn, yt-dlp, openai (for SiliconFlow ASR), litellm, python-dotenv, pyyaml, aiofiles

---

### Task 1: Project Scaffolding

**Files:**
- Create: `requirements.txt`
- Create: `.env.example`
- Create: `config.yaml`

**Step 1: Create `requirements.txt`**

```
fastapi==0.115.5
uvicorn[standard]==0.32.1
yt-dlp==2024.11.18
openai==1.57.0
litellm==1.55.0
python-dotenv==1.0.1
pyyaml==6.0.2
aiofiles==24.1.0
httpx==0.27.2
```

**Step 2: Create `.env.example`**

```bash
# Anthropic Claude
ANTHROPIC_API_KEY=

# OpenAI GPT
OPENAI_API_KEY=

# DeepSeek
DEEPSEEK_API_KEY=

# Alibaba 通义千问
DASHSCOPE_API_KEY=

# Google Gemini
GEMINI_API_KEY=

# SiliconFlow (语音识别 Whisper)
SILICONFLOW_API_KEY=
```

**Step 3: Create `config.yaml`**

```yaml
models:
  - id: claude-sonnet-4-5
    name: "Claude Sonnet 4.5"
    provider: anthropic
    litellm_model: "claude-sonnet-4-5"
    api_key_env: ANTHROPIC_API_KEY

  - id: claude-haiku-3-5
    name: "Claude Haiku 3.5"
    provider: anthropic
    litellm_model: "claude-haiku-3-5"
    api_key_env: ANTHROPIC_API_KEY

  - id: gpt-4o
    name: "GPT-4o"
    provider: openai
    litellm_model: "gpt-4o"
    api_key_env: OPENAI_API_KEY

  - id: gpt-4o-mini
    name: "GPT-4o Mini"
    provider: openai
    litellm_model: "gpt-4o-mini"
    api_key_env: OPENAI_API_KEY

  - id: deepseek-chat
    name: "DeepSeek V3"
    provider: deepseek
    litellm_model: "deepseek/deepseek-chat"
    api_key_env: DEEPSEEK_API_KEY

  - id: qwen-plus
    name: "通义千问 Plus"
    provider: dashscope
    litellm_model: "openai/qwen-plus"
    api_base: "https://dashscope.aliyuncs.com/compatible-mode/v1"
    api_key_env: DASHSCOPE_API_KEY

  - id: gemini-2-flash
    name: "Gemini 2.0 Flash"
    provider: google
    litellm_model: "gemini/gemini-2.0-flash"
    api_key_env: GEMINI_API_KEY

asr:
  provider: siliconflow
  model: "FunAudioLLM/SenseVoiceSmall"
  base_url: "https://api.siliconflow.cn/v1"
  api_key_env: SILICONFLOW_API_KEY

prompts:
  summarize: "请对以下视频文案进行总结，提炼核心观点，用简洁的语言输出3-5个要点：\n\n{transcript}"
  rewrite: "请对以下视频文案进行改写，保持核心意思不变，但使表达更加流畅自然、吸引人：\n\n{transcript}"
  recreate: "请基于以下视频文案的主题和核心观点，创作一篇全新的短视频脚本，要有吸引人的开头、清晰的逻辑和有力的结尾：\n\n{transcript}"
```

**Step 4: Install dependencies**

```bash
pip install -r requirements.txt
```

Expected: All packages install without errors.

**Step 5: Commit**

```bash
git add requirements.txt .env.example config.yaml
git commit -m "chore: add project scaffolding and configuration"
```

---

### Task 2: FastAPI Application Skeleton

**Files:**
- Create: `app.py`
- Create: `static/index.html` (placeholder)

**Step 1: Create placeholder `static/index.html`**

```bash
mkdir -p static
```

Write `static/index.html`:

```html
<!DOCTYPE html>
<html><body><h1>抖音视频文案助手</h1><p>Coming soon...</p></body></html>
```

**Step 2: Create `app.py`**

```python
import os
import yaml
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import uvicorn

load_dotenv()

app = FastAPI(title="抖音视频文案助手")

# Serve static files
app.mount("/static", StaticFiles(directory="static"), name="static")


def load_config() -> dict:
    with open("config.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


@app.get("/")
async def root():
    return FileResponse("static/index.html")


@app.get("/health")
async def health():
    return {"status": "ok"}


if __name__ == "__main__":
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
```

**Step 3: Verify the server starts**

```bash
python app.py
```

Expected output:
```
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

Open browser at `http://localhost:8000` — should show "Coming soon...".

Stop server with Ctrl+C.

**Step 4: Commit**

```bash
git add app.py static/index.html
git commit -m "feat: add FastAPI skeleton with static file serving"
```

---

### Task 3: Models API Endpoint

**Files:**
- Modify: `app.py`

**Step 1: Write the test**

Create `tests/test_models_api.py`:

```python
import pytest
from fastapi.testclient import TestClient
from app import app

client = TestClient(app)


def test_get_models_returns_list():
    response = client.get("/api/models")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) > 0


def test_model_has_required_fields():
    response = client.get("/api/models")
    models = response.json()
    for model in models:
        assert "id" in model
        assert "name" in model
        assert "provider" in model
```

**Step 2: Run test to verify it fails**

```bash
mkdir -p tests
# Create tests/__init__.py
touch tests/__init__.py
pytest tests/test_models_api.py -v
```

Expected: FAIL — `404` because endpoint doesn't exist yet.

**Step 3: Add `/api/models` endpoint to `app.py`**

Add after `load_config()`:

```python
@app.get("/api/models")
async def get_models():
    config = load_config()
    return [
        {
            "id": m["id"],
            "name": m["name"],
            "provider": m["provider"],
        }
        for m in config["models"]
    ]
```

**Step 4: Run test to verify it passes**

```bash
pytest tests/test_models_api.py -v
```

Expected: PASS for both tests.

**Step 5: Commit**

```bash
git add app.py tests/test_models_api.py tests/__init__.py
git commit -m "feat: add GET /api/models endpoint"
```

---

### Task 4: Audio Extraction Service

**Files:**
- Create: `services/extractor.py`

**Step 1: Write the test**

Create `tests/test_extractor.py`:

```python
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
```

**Step 2: Run test to verify it fails**

```bash
mkdir -p services
touch services/__init__.py
pytest tests/test_extractor.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'services.extractor'`

**Step 3: Create `services/extractor.py`**

```python
import glob
import os
import tempfile
import yt_dlp


def extract_audio(url: str) -> str:
    """
    Download audio-only from a Douyin URL.
    Returns the path to the downloaded audio file.
    Caller is responsible for deleting the file.
    """
    tmp_dir = tempfile.mkdtemp()
    output_template = os.path.join(tmp_dir, "%(id)s.%(ext)s")

    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": output_template,
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "128",
            }
        ],
        "quiet": True,
        "no_warnings": True,
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.extract_info(url, download=True)

    # Find the downloaded file
    files = glob.glob(os.path.join(tmp_dir, "*"))
    if not files:
        raise RuntimeError(f"No audio file found after download in {tmp_dir}")

    return files[0]
```

**Step 4: Run test to verify it passes**

```bash
pytest tests/test_extractor.py -v
```

Expected: PASS.

**Step 5: Commit**

```bash
git add services/__init__.py services/extractor.py tests/test_extractor.py
git commit -m "feat: add audio extraction service using yt-dlp"
```

---

### Task 5: Speech Recognition Service

**Files:**
- Create: `services/transcriber.py`

**Step 1: Write the test**

Create `tests/test_transcriber.py`:

```python
import pytest
from unittest.mock import patch, MagicMock
from services.transcriber import transcribe_audio


def test_transcribe_audio_returns_string():
    mock_response = MagicMock()
    mock_response.text = "这是一段测试文案内容"

    with patch("services.transcriber.openai.OpenAI") as mock_client_class:
        mock_client = MagicMock()
        mock_client.audio.transcriptions.create = MagicMock(return_value=mock_response)
        mock_client_class.return_value = mock_client

        result = transcribe_audio("/fake/path/audio.mp3", api_key="test-key")
        assert isinstance(result, str)
        assert len(result) > 0


def test_transcribe_audio_raises_on_missing_key():
    with pytest.raises(ValueError, match="SiliconFlow API key"):
        transcribe_audio("/fake/path/audio.mp3", api_key="")
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/test_transcriber.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'services.transcriber'`

**Step 3: Create `services/transcriber.py`**

```python
import openai
import yaml
from pathlib import Path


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
```

**Step 4: Run test to verify it passes**

```bash
pytest tests/test_transcriber.py -v
```

Expected: PASS.

**Step 5: Commit**

```bash
git add services/transcriber.py tests/test_transcriber.py
git commit -m "feat: add speech recognition service using SiliconFlow Whisper"
```

---

### Task 6: `/api/extract` Endpoint

**Files:**
- Modify: `app.py`

**Step 1: Write the test**

Add to `tests/test_extract_api.py`:

```python
import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient
from app import app

client = TestClient(app)


def test_extract_requires_url():
    response = client.post("/api/extract", json={})
    assert response.status_code == 422  # validation error


def test_extract_requires_api_key():
    response = client.post("/api/extract", json={
        "url": "https://www.douyin.com/video/123",
        "siliconflow_api_key": ""
    })
    assert response.status_code == 400
    assert "api_key" in response.json()["detail"].lower()


def test_extract_success():
    with patch("app.extract_audio", return_value="/tmp/test.mp3"), \
         patch("app.transcribe_audio", return_value="测试文案内容"), \
         patch("os.unlink"):
        response = client.post("/api/extract", json={
            "url": "https://www.douyin.com/video/123",
            "siliconflow_api_key": "test-key"
        })
    assert response.status_code == 200
    assert response.json()["transcript"] == "测试文案内容"
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/test_extract_api.py -v
```

Expected: FAIL — endpoint doesn't exist.

**Step 3: Add `/api/extract` endpoint to `app.py`**

Add these imports at the top of `app.py`:

```python
import os
from fastapi import HTTPException
from pydantic import BaseModel
from services.extractor import extract_audio
from services.transcriber import transcribe_audio
```

Add the request model and endpoint:

```python
class ExtractRequest(BaseModel):
    url: str
    siliconflow_api_key: str = ""


@app.post("/api/extract")
async def extract(request: ExtractRequest):
    if not request.siliconflow_api_key:
        # Fall back to environment variable
        api_key = os.getenv("SILICONFLOW_API_KEY", "")
    else:
        api_key = request.siliconflow_api_key

    if not api_key:
        raise HTTPException(
            status_code=400,
            detail="SiliconFlow api_key is required. Set it in Settings or .env file."
        )

    audio_path = None
    try:
        audio_path = extract_audio(request.url)
        transcript = transcribe_audio(audio_path, api_key=api_key)
        return {"transcript": transcript}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if audio_path and os.path.exists(audio_path):
            os.unlink(audio_path)
            # Also remove parent temp dir if empty
            parent = os.path.dirname(audio_path)
            try:
                os.rmdir(parent)
            except OSError:
                pass
```

**Step 4: Run test to verify it passes**

```bash
pytest tests/test_extract_api.py -v
```

Expected: PASS for all 3 tests.

**Step 5: Commit**

```bash
git add app.py tests/test_extract_api.py
git commit -m "feat: add POST /api/extract endpoint"
```

---

### Task 7: AI Processing Service (LiteLLM)

**Files:**
- Create: `services/processor.py`

**Step 1: Write the test**

Create `tests/test_processor.py`:

```python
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
    config = get_model_config("claude-sonnet-4-5")
    assert config["litellm_model"] == "claude-sonnet-4-5"


def test_get_model_config_invalid():
    with pytest.raises(ValueError, match="Model not found"):
        get_model_config("nonexistent-model")
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/test_processor.py -v
```

Expected: FAIL — module doesn't exist.

**Step 3: Create `services/processor.py`**

```python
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
    import os

    if api_keys:
        for key, value in api_keys.items():
            if value:
                os.environ[key] = value

    model_config = get_model_config(model_id)
    litellm_model = model_config["litellm_model"]
    api_base = model_config.get("api_base")

    prompt = build_prompt(action, transcript, custom_prompt)

    kwargs = {
        "model": litellm_model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": True,
    }
    if api_base:
        kwargs["api_base"] = api_base

    response = litellm.completion(**kwargs)

    for chunk in response:
        delta = chunk.choices[0].delta
        if delta.content:
            yield delta.content
```

**Step 4: Run test to verify it passes**

```bash
pytest tests/test_processor.py -v
```

Expected: PASS for all tests.

**Step 5: Commit**

```bash
git add services/processor.py tests/test_processor.py
git commit -m "feat: add AI processing service with LiteLLM streaming"
```

---

### Task 8: `/api/process` Streaming Endpoint

**Files:**
- Modify: `app.py`

**Step 1: Write the test**

Create `tests/test_process_api.py`:

```python
import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient
from app import app

client = TestClient(app)


def test_process_requires_transcript():
    response = client.post("/api/process", json={
        "model_id": "claude-sonnet-4-5",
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
            "model_id": "claude-sonnet-4-5",
            "transcript": "测试文案",
            "action": "summarize",
            "api_keys": {},
        }) as response:
            assert response.status_code == 200
            content = b"".join(response.iter_bytes())
            assert b"data:" in content
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/test_process_api.py -v
```

Expected: FAIL — endpoint doesn't exist.

**Step 3: Add `/api/process` endpoint to `app.py`**

Add these imports:

```python
from fastapi.responses import StreamingResponse
from services.processor import stream_ai_response
```

Add the model and endpoint:

```python
class ProcessRequest(BaseModel):
    model_id: str
    transcript: str
    action: str = "summarize"
    custom_prompt: str = ""
    api_keys: dict = {}


@app.post("/api/process")
async def process(request: ProcessRequest):
    def generate():
        try:
            for chunk in stream_ai_response(
                model_id=request.model_id,
                transcript=request.transcript,
                action=request.action,
                custom_prompt=request.custom_prompt,
                api_keys=request.api_keys,
            ):
                # SSE format
                yield f"data: {chunk}\n\n"
        except Exception as e:
            yield f"data: [ERROR] {str(e)}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
```

**Step 4: Run all tests**

```bash
pytest tests/ -v
```

Expected: All tests PASS.

**Step 5: Commit**

```bash
git add app.py tests/test_process_api.py
git commit -m "feat: add POST /api/process SSE streaming endpoint"
```

---

### Task 9: Frontend HTML — Complete Single Page UI

**Files:**
- Modify: `static/index.html`

**Step 1: Write the complete `static/index.html`**

Replace placeholder content with the full UI:

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>抖音视频文案助手</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; background: #f5f5f5; color: #333; }

    .container { max-width: 900px; margin: 0 auto; padding: 20px; }

    header { text-align: center; padding: 24px 0 16px; }
    header h1 { font-size: 1.8rem; color: #1a1a1a; }
    header p { color: #666; margin-top: 6px; font-size: 0.9rem; }

    .card { background: #fff; border-radius: 12px; padding: 20px; margin-bottom: 16px; box-shadow: 0 1px 4px rgba(0,0,0,0.08); }
    .card h2 { font-size: 1rem; font-weight: 600; color: #555; margin-bottom: 14px; display: flex; align-items: center; gap: 8px; }
    .card h2 .badge { background: #fe2c55; color: #fff; border-radius: 50%; width: 22px; height: 22px; display: inline-flex; align-items: center; justify-content: center; font-size: 0.75rem; }

    input[type="text"], textarea, select {
      width: 100%; padding: 10px 14px; border: 1px solid #ddd; border-radius: 8px;
      font-size: 0.95rem; font-family: inherit; outline: none; transition: border-color 0.2s;
    }
    input[type="text"]:focus, textarea:focus, select:focus { border-color: #fe2c55; }
    textarea { resize: vertical; min-height: 120px; line-height: 1.6; }

    .row { display: flex; gap: 10px; align-items: center; }
    .row input { flex: 1; }

    button { padding: 10px 20px; border: none; border-radius: 8px; cursor: pointer; font-size: 0.9rem; font-weight: 500; transition: all 0.2s; }
    .btn-primary { background: #fe2c55; color: #fff; }
    .btn-primary:hover { background: #e0234a; }
    .btn-primary:disabled { background: #ccc; cursor: not-allowed; }
    .btn-secondary { background: #f0f0f0; color: #333; }
    .btn-secondary:hover { background: #e0e0e0; }
    .btn-action { background: #f0f0f0; color: #333; flex: 1; }
    .btn-action.active { background: #fe2c55; color: #fff; }

    .action-row { display: flex; gap: 8px; margin-bottom: 12px; }

    .status { font-size: 0.85rem; color: #888; margin-top: 8px; min-height: 20px; }
    .status.error { color: #e53e3e; }
    .status.success { color: #38a169; }

    .copy-row { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
    .copy-row span { font-size: 0.85rem; color: #888; }
    .btn-copy { padding: 4px 12px; font-size: 0.8rem; background: #f0f0f0; color: #555; border-radius: 6px; }

    #result-text { min-height: 150px; background: #fafafa; }

    details { margin-top: 8px; }
    summary { cursor: pointer; font-size: 0.9rem; color: #888; padding: 8px 0; user-select: none; }
    .settings-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-top: 12px; }
    .settings-grid label { font-size: 0.8rem; color: #666; display: block; margin-bottom: 4px; }
    .settings-grid input[type="text"] { font-size: 0.85rem; }

    @media (max-width: 600px) {
      .settings-grid { grid-template-columns: 1fr; }
      .action-row { flex-wrap: wrap; }
    }

    .spinner { display: inline-block; width: 14px; height: 14px; border: 2px solid #ccc; border-top-color: #fe2c55; border-radius: 50%; animation: spin 0.8s linear infinite; vertical-align: middle; margin-right: 6px; }
    @keyframes spin { to { transform: rotate(360deg); } }
  </style>
</head>
<body>
<div class="container">
  <header>
    <h1>抖音视频文案助手</h1>
    <p>输入视频链接 → 提取文案 → AI 改写/总结/二创</p>
  </header>

  <!-- Section 1: URL Input -->
  <div class="card">
    <h2><span class="badge">1</span>视频链接</h2>
    <div class="row">
      <input type="text" id="url-input" placeholder="粘贴抖音视频链接，例如 https://v.douyin.com/xxxx" />
      <button class="btn-primary" id="extract-btn" onclick="extractTranscript()">提取文案</button>
    </div>
    <div class="status" id="extract-status"></div>
  </div>

  <!-- Section 2: Transcript -->
  <div class="card">
    <div class="copy-row">
      <h2><span class="badge">2</span>原始文案</h2>
      <button class="btn-copy" onclick="copyText('transcript-text')">复制</button>
    </div>
    <textarea id="transcript-text" placeholder="文案将在这里显示，也可以直接粘贴文案..."></textarea>
  </div>

  <!-- Section 3: AI Processing -->
  <div class="card">
    <h2><span class="badge">3</span>AI 处理</h2>

    <div style="margin-bottom:12px;">
      <label style="font-size:0.85rem;color:#666;display:block;margin-bottom:6px;">选择模型</label>
      <select id="model-select"></select>
    </div>

    <div class="action-row">
      <button class="btn-action active" id="action-summarize" onclick="setAction('summarize')">总结要点</button>
      <button class="btn-action" id="action-rewrite" onclick="setAction('rewrite')">改写文案</button>
      <button class="btn-action" id="action-recreate" onclick="setAction('recreate')">二次创作</button>
      <button class="btn-action" id="action-custom" onclick="setAction('custom')">自定义</button>
    </div>

    <div id="custom-prompt-area" style="display:none;margin-bottom:12px;">
      <textarea id="custom-prompt" placeholder="输入自定义提示词，用 {transcript} 代表原文案" style="min-height:80px;"></textarea>
    </div>

    <button class="btn-primary" id="process-btn" onclick="processTranscript()" style="width:100%;">执行</button>
    <div class="status" id="process-status"></div>

    <div style="margin-top:16px;">
      <div class="copy-row">
        <span>处理结果</span>
        <button class="btn-copy" onclick="copyText('result-text')">复制</button>
      </div>
      <textarea id="result-text" placeholder="AI 处理结果将在这里流式显示..." readonly></textarea>
    </div>
  </div>

  <!-- Settings -->
  <div class="card">
    <details>
      <summary>⚙️ 设置（API 密钥）</summary>
      <div class="settings-grid">
        <div>
          <label>Anthropic API Key</label>
          <input type="text" id="key-anthropic" placeholder="sk-ant-..." />
        </div>
        <div>
          <label>OpenAI API Key</label>
          <input type="text" id="key-openai" placeholder="sk-..." />
        </div>
        <div>
          <label>DeepSeek API Key</label>
          <input type="text" id="key-deepseek" placeholder="sk-..." />
        </div>
        <div>
          <label>阿里云 DashScope Key（通义）</label>
          <input type="text" id="key-dashscope" placeholder="sk-..." />
        </div>
        <div>
          <label>Google Gemini API Key</label>
          <input type="text" id="key-gemini" placeholder="AIza..." />
        </div>
        <div>
          <label>SiliconFlow API Key（语音识别）</label>
          <input type="text" id="key-siliconflow" placeholder="sk-..." />
        </div>
      </div>
      <div style="margin-top:12px;display:flex;gap:8px;">
        <button class="btn-primary" onclick="saveKeys()">保存</button>
        <button class="btn-secondary" onclick="clearKeys()">清除</button>
      </div>
      <p style="font-size:0.78rem;color:#aaa;margin-top:8px;">密钥保存在浏览器本地，不会上传到服务器。也可在项目根目录创建 .env 文件。</p>
    </details>
  </div>
</div>

<script>
const KEY_MAP = {
  anthropic: 'ANTHROPIC_API_KEY',
  openai: 'OPENAI_API_KEY',
  deepseek: 'DEEPSEEK_API_KEY',
  dashscope: 'DASHSCOPE_API_KEY',
  gemini: 'GEMINI_API_KEY',
  siliconflow: 'SILICONFLOW_API_KEY',
};

let currentAction = 'summarize';

// Load models on startup
async function loadModels() {
  const res = await fetch('/api/models');
  const models = await res.json();
  const select = document.getElementById('model-select');
  select.innerHTML = models.map(m =>
    `<option value="${m.id}">${m.name}</option>`
  ).join('');
}

// Load saved API keys from localStorage
function loadKeys() {
  for (const [field, envKey] of Object.entries(KEY_MAP)) {
    const saved = localStorage.getItem(envKey);
    if (saved) document.getElementById(`key-${field}`).value = saved;
  }
}

function saveKeys() {
  for (const [field, envKey] of Object.entries(KEY_MAP)) {
    const val = document.getElementById(`key-${field}`).value.trim();
    if (val) localStorage.setItem(envKey, val);
    else localStorage.removeItem(envKey);
  }
  alert('API 密钥已保存');
}

function clearKeys() {
  for (const envKey of Object.values(KEY_MAP)) {
    localStorage.removeItem(envKey);
  }
  for (const field of Object.keys(KEY_MAP)) {
    document.getElementById(`key-${field}`).value = '';
  }
}

function getApiKeys() {
  const keys = {};
  for (const [field, envKey] of Object.entries(KEY_MAP)) {
    const val = localStorage.getItem(envKey);
    if (val) keys[envKey] = val;
  }
  return keys;
}

function setAction(action) {
  currentAction = action;
  ['summarize', 'rewrite', 'recreate', 'custom'].forEach(a => {
    document.getElementById(`action-${a}`).classList.toggle('active', a === action);
  });
  document.getElementById('custom-prompt-area').style.display =
    action === 'custom' ? 'block' : 'none';
}

function setStatus(id, msg, type = '') {
  const el = document.getElementById(id);
  el.textContent = msg;
  el.className = 'status' + (type ? ` ${type}` : '');
}

async function extractTranscript() {
  const url = document.getElementById('url-input').value.trim();
  if (!url) { setStatus('extract-status', '请输入视频链接', 'error'); return; }

  const btn = document.getElementById('extract-btn');
  btn.disabled = true;
  setStatus('extract-status', '⏳ 正在下载音频...');

  try {
    const apiKeys = getApiKeys();
    const res = await fetch('/api/extract', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        url,
        siliconflow_api_key: apiKeys['SILICONFLOW_API_KEY'] || '',
      }),
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || '提取失败');
    }

    const data = await res.json();
    document.getElementById('transcript-text').value = data.transcript;
    setStatus('extract-status', '✅ 文案提取成功', 'success');
  } catch (e) {
    setStatus('extract-status', `❌ ${e.message}`, 'error');
  } finally {
    btn.disabled = false;
  }
}

async function processTranscript() {
  const transcript = document.getElementById('transcript-text').value.trim();
  if (!transcript) { setStatus('process-status', '请先提取或输入文案', 'error'); return; }

  const modelId = document.getElementById('model-select').value;
  const btn = document.getElementById('process-btn');
  const resultArea = document.getElementById('result-text');

  btn.disabled = true;
  resultArea.value = '';
  setStatus('process-status', '⏳ AI 处理中...');

  try {
    const res = await fetch('/api/process', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        model_id: modelId,
        transcript,
        action: currentAction,
        custom_prompt: document.getElementById('custom-prompt').value,
        api_keys: getApiKeys(),
      }),
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || '处理失败');
    }

    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop();

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          const content = line.slice(6);
          if (content === '[DONE]') {
            setStatus('process-status', '✅ 处理完成', 'success');
          } else if (content.startsWith('[ERROR]')) {
            setStatus('process-status', `❌ ${content.slice(7)}`, 'error');
          } else {
            resultArea.value += content;
            resultArea.scrollTop = resultArea.scrollHeight;
          }
        }
      }
    }
  } catch (e) {
    setStatus('process-status', `❌ ${e.message}`, 'error');
  } finally {
    btn.disabled = false;
  }
}

function copyText(id) {
  const el = document.getElementById(id);
  navigator.clipboard.writeText(el.value).then(() => {
    const orig = event.target.textContent;
    event.target.textContent = '已复制';
    setTimeout(() => event.target.textContent = orig, 1500);
  });
}

// Init
loadModels();
loadKeys();
</script>
</body>
</html>
```

**Step 2: Manual verification**

Start the server:

```bash
python app.py
```

Open `http://localhost:8000` in the browser. Verify:
- [ ] Page loads with proper styling
- [ ] Model dropdown shows all configured models
- [ ] Settings panel expands and saves API keys to localStorage
- [ ] Action buttons toggle correctly (highlight active)
- [ ] Custom prompt textarea shows/hides based on action selection

**Step 3: Commit**

```bash
git add static/index.html
git commit -m "feat: add complete single-page frontend UI"
```

---

### Task 10: End-to-End Manual Test

**Step 1: Set up a test `.env` file**

Copy `.env.example` to `.env` and fill in at least `SILICONFLOW_API_KEY` and one AI model key.

```bash
cp .env.example .env
# Edit .env with your actual API keys
```

**Step 2: Start the server**

```bash
python app.py
```

**Step 3: Test the full flow**

1. Open `http://localhost:8000`
2. Paste a real Douyin video URL (e.g., from 抖音 app sharing)
3. Click "提取文案" — status should show "下载中 → 识别中 → 完成"
4. Verify transcript text appears in the textarea
5. Select a model and action (e.g., "总结要点")
6. Click "执行" — result should stream in real-time
7. Click "复制" on the result — verify clipboard content

**Step 4: Run full test suite**

```bash
pytest tests/ -v
```

Expected: All tests PASS.

**Step 5: Final commit**

```bash
git add .env.example  # Make sure .env is in .gitignore
echo ".env" >> .gitignore
git add .gitignore
git commit -m "chore: add .gitignore and finalize project"
```

---

## Quick Reference

**Start server:**
```bash
pip install -r requirements.txt
python app.py
```

**Run tests:**
```bash
pytest tests/ -v
```

**Add a new AI model:** Edit `config.yaml`, add entry under `models:`, restart server.

**SiliconFlow Whisper:** Free tier at [siliconflow.cn](https://siliconflow.cn). Model: `FunAudioLLM/SenseVoiceSmall` (optimized for Chinese).
