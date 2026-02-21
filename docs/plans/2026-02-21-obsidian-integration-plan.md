# Obsidian 集成实现计划

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 提取文案后自动将原始文案写入本地 Obsidian vault，AI 处理完成后通过按钮追加结果到同一篇笔记。

**Architecture:** 后端新增 `services/obsidian_writer.py` 负责文件读写，`app.py` 增加 `POST /api/obsidian/save` 路由。前端在提取成功后自动调用该接口（写原始文案），并在 AI 结果区新增「保存到 Obsidian」按钮（追加 AI 结果）。vault 路径配置在 `config.yaml`。

**Tech Stack:** Python 标准库（os、datetime、urllib.parse），FastAPI，原生 JS

---

### Task 1: obsidian_writer 服务层

**Files:**
- Create: `services/obsidian_writer.py`
- Create: `tests/test_obsidian_writer.py`

**Step 1: 写失败测试**

创建 `tests/test_obsidian_writer.py`，内容如下：

```python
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
        content = open(note_path, encoding="utf-8").read()
        assert "这是文案" in content
        assert "source: https://www.douyin.com/video/123456" in content
        assert "date: 2026-02-21" in content
        assert "# 原始文案" in content


def test_save_transcript_overwrites_existing():
    with tempfile.TemporaryDirectory() as vault:
        save_transcript(vault, "https://www.douyin.com/video/123456", "旧文案", date(2026, 2, 21))
        save_transcript(vault, "https://www.douyin.com/video/123456", "新文案", date(2026, 2, 21))
        content = open(os.path.join(vault, "2026-02-21-123456.md"), encoding="utf-8").read()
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
        content = open(os.path.join(vault, "2026-02-21-123456.md"), encoding="utf-8").read()
        assert "这是AI总结内容" in content
        assert "Claude Sonnet 4.6" in content
        assert "总结要点" in content


def test_append_ai_result_multiple_times():
    with tempfile.TemporaryDirectory() as vault:
        save_transcript(vault, "https://www.douyin.com/video/123456", "文案", date(2026, 2, 21))
        append_ai_result(vault, "https://www.douyin.com/video/123456", "总结结果", "summarize", "Claude Sonnet 4.6", date(2026, 2, 21))
        append_ai_result(vault, "https://www.douyin.com/video/123456", "改写结果", "rewrite", "DeepSeek V3", date(2026, 2, 21))
        content = open(os.path.join(vault, "2026-02-21-123456.md"), encoding="utf-8").read()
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
```

**Step 2: 运行测试，确认全部失败**

```bash
cd E:/workspace/claude/douyin
python -m pytest tests/test_obsidian_writer.py -v
```

预期：`ModuleNotFoundError: No module named 'services.obsidian_writer'`

**Step 3: 实现 `services/obsidian_writer.py`**

创建文件，内容如下：

```python
import os
from datetime import date as date_type, datetime
from urllib.parse import urlparse

ACTION_LABELS = {
    "summarize": "总结要点",
    "rewrite": "改写文案",
    "recreate": "二次创作",
    "custom": "自定义",
}


def _extract_video_id(video_url: str) -> str:
    path = urlparse(video_url).path.rstrip("/")
    return path.split("/")[-1] or "unknown"


def _get_note_path(vault_path: str, video_url: str, today: date_type) -> str:
    video_id = _extract_video_id(video_url)
    filename = f"{today.strftime('%Y-%m-%d')}-{video_id}.md"
    return os.path.join(vault_path, filename)


def save_transcript(
    vault_path: str,
    video_url: str,
    transcript: str,
    today: date_type = None,
) -> str:
    """Create (or overwrite) the note with frontmatter and transcript."""
    if today is None:
        today = date_type.today()
    if not os.path.isdir(vault_path):
        raise FileNotFoundError(f"Obsidian vault 路径不存在：{vault_path}")
    note_path = _get_note_path(vault_path, video_url, today)
    content = (
        f"---\n"
        f"source: {video_url}\n"
        f"date: {today.strftime('%Y-%m-%d')}\n"
        f"---\n\n"
        f"# 原始文案\n\n"
        f"{transcript}\n\n"
        f"# AI 处理结果\n"
    )
    with open(note_path, "w", encoding="utf-8") as f:
        f.write(content)
    return note_path


def append_ai_result(
    vault_path: str,
    video_url: str,
    ai_result: str,
    action: str,
    model_name: str,
    today: date_type = None,
) -> str:
    """Append an AI result section to the existing note."""
    if today is None:
        today = date_type.today()
    if not os.path.isdir(vault_path):
        raise FileNotFoundError(f"Obsidian vault 路径不存在：{vault_path}")
    note_path = _get_note_path(vault_path, video_url, today)
    action_label = ACTION_LABELS.get(action, action)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    section = f"\n## {action_label} · {model_name} · {timestamp}\n\n{ai_result}\n"
    with open(note_path, "a", encoding="utf-8") as f:
        f.write(section)
    return note_path
```

**Step 4: 运行测试，确认全部通过**

```bash
python -m pytest tests/test_obsidian_writer.py -v
```

预期：`7 passed`

**Step 5: 提交**

```bash
git add services/obsidian_writer.py tests/test_obsidian_writer.py
git commit -m "feat: add obsidian_writer service for note creation and AI result appending"
```

---

### Task 2: API 路由 + 配置

**Files:**
- Modify: `config.yaml`（末尾新增 obsidian 配置块）
- Modify: `app.py`（新增导入 + 请求模型 + 路由，约在第 13 行新增导入，第 76 行之前新增请求模型，末尾 `/health` 之前新增路由）
- Create: `tests/test_obsidian_api.py`

**Step 1: 写失败测试**

创建 `tests/test_obsidian_api.py`，内容如下：

```python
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
```

**Step 2: 运行测试，确认路由不存在相关测试失败**

```bash
python -m pytest tests/test_obsidian_api.py -v
```

预期：`test_obsidian_save_transcript_calls_save_transcript` 等路由测试返回 404，校验类测试返回 422。

**Step 3: 修改 `config.yaml`**

在文件末尾（第 68 行之后）追加：

```yaml

obsidian:
  vault_path: "E:/workspace/obsidian"
```

**Step 4: 修改 `app.py`**

在第 13 行（`import uvicorn` 之后）新增导入：

```python
from services.obsidian_writer import save_transcript as obsidian_save_transcript
from services.obsidian_writer import append_ai_result as obsidian_append_ai_result
```

在 `ProcessRequest` 类（第 76 行）之前新增请求模型：

```python
class ObsidianSaveRequest(BaseModel):
    video_url: str
    transcript: str
    ai_result: str = ""
    action: str = ""
    model_name: str = ""
```

在 `@app.get("/health")` 路由（约第 115 行）之前新增路由：

```python
@app.post("/api/obsidian/save")
async def obsidian_save(request: ObsidianSaveRequest):
    config = load_config()
    vault_path = config.get("obsidian", {}).get("vault_path", "").strip()
    if not vault_path:
        raise HTTPException(
            status_code=500,
            detail="Obsidian vault_path 未配置，请在 config.yaml 中设置 obsidian.vault_path",
        )
    try:
        if request.ai_result:
            obsidian_append_ai_result(
                vault_path, request.video_url, request.ai_result,
                request.action, request.model_name,
            )
        else:
            obsidian_save_transcript(vault_path, request.video_url, request.transcript)
        return {"ok": True}
    except FileNotFoundError as e:
        raise HTTPException(status_code=500, detail=str(e))
```

**Step 5: 运行测试，确认全部通过**

```bash
python -m pytest tests/test_obsidian_api.py -v
```

预期：`6 passed`

**Step 6: 运行全量测试，确认无回归**

```bash
python -m pytest tests/ -v
```

预期：全部 pass（原有测试 + 新测试）

**Step 7: 提交**

```bash
git add config.yaml app.py tests/test_obsidian_api.py
git commit -m "feat: add POST /api/obsidian/save endpoint and vault_path config"
```

---

### Task 3: 前端改动

**Files:**
- Modify: `static/index.html`

涉及三处改动：
1. AI 结果区的「复制」按钮旁新增「保存到 Obsidian」按钮
2. `extractTranscript()` 函数成功后自动保存
3. 新增 `saveToObsidian()` 和 `appendToObsidian()` 函数

**Step 1: 修改 AI 结果区 HTML（第 116-122 行）**

将：
```html
    <div style="margin-top:16px;">
      <div class="copy-row">
        <span>处理结果</span>
        <button class="btn-copy" onclick="copyText(event, 'result-text')">复制</button>
      </div>
      <textarea id="result-text" placeholder="AI 处理结果将在这里流式显示..." readonly></textarea>
    </div>
```

替换为：
```html
    <div style="margin-top:16px;">
      <div class="copy-row">
        <span>处理结果</span>
        <div style="display:flex;gap:8px;">
          <button class="btn-copy" onclick="copyText(event, 'result-text')">复制</button>
          <button class="btn-copy" id="obsidian-btn" onclick="appendToObsidian(event)">保存到 Obsidian</button>
        </div>
      </div>
      <textarea id="result-text" placeholder="AI 处理结果将在这里流式显示..." readonly></textarea>
    </div>
```

**Step 2: 修改 `extractTranscript()` 函数，成功后自动保存**

将（第 258-261 行）：
```javascript
    const data = await res.json();
    document.getElementById('transcript-text').value = data.transcript;
    setStatus('extract-status', '✅ 文案提取成功', 'success');
```

替换为：
```javascript
    const data = await res.json();
    document.getElementById('transcript-text').value = data.transcript;
    const saved = await saveToObsidian(url, data.transcript, '', '', '');
    setStatus('extract-status', saved ? '✅ 文案提取成功，已保存到 Obsidian' : '✅ 文案提取成功', 'success');
```

**Step 3: 在 `</script>` 标签（第 340 行）之前新增两个函数**

在 `loadModels();` 这行（第 339 行）之前插入：

```javascript
async function saveToObsidian(videoUrl, transcript, aiResult, action, modelName) {
  try {
    const res = await fetch('/api/obsidian/save', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        video_url: videoUrl,
        transcript,
        ai_result: aiResult,
        action,
        model_name: modelName,
      }),
    });
    return res.ok;
  } catch (e) {
    console.warn('Obsidian 保存失败:', e);
    return false;
  }
}

async function appendToObsidian(event) {
  const aiResult = document.getElementById('result-text').value.trim();
  if (!aiResult) return;
  const videoUrl = document.getElementById('url-input').value.trim();
  const transcript = document.getElementById('transcript-text').value.trim();
  const modelName = document.getElementById('model-select').selectedOptions[0].text;
  const btn = event.target;
  const orig = btn.textContent;
  btn.disabled = true;
  const saved = await saveToObsidian(videoUrl, transcript, aiResult, currentAction, modelName);
  btn.textContent = saved ? '已保存 ✓' : '保存失败';
  setTimeout(() => { btn.textContent = orig; btn.disabled = false; }, 2000);
}

```

**Step 4: 手动验证**

启动服务器：

```bash
python app.py
```

打开 `http://localhost:8000`，粘贴一个真实的抖音视频链接，点击「提取文案」。

预期：
- 提取成功后状态栏显示「✅ 文案提取成功，已保存到 Obsidian」
- 在 `E:\workspace\obsidian` 中出现 `YYYY-MM-DD-<video_id>.md` 文件
- 文件内容包含 frontmatter、原始文案

再选择模型，点击「执行」，等 AI 结果生成完毕，点击「保存到 Obsidian」。

预期：
- 按钮短暂显示「已保存 ✓」
- 打开同一个 `.md` 文件，末尾出现新的 `## 总结要点 · <模型名> · <时间>` 小节

**Step 5: 提交**

```bash
git add static/index.html
git commit -m "feat: auto-save transcript to Obsidian on extract, add append button for AI results"
```

---

### Task 4: 推送到 GitHub

```bash
git push origin master
```
