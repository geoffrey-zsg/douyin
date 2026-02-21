# Obsidian 集成设计文档

**日期：** 2026-02-21
**状态：** 待实现

## 概述

为抖音视频文案助手添加 Obsidian 笔记写入功能。提取文案后自动保存原始文案，AI 处理完成后通过手动按钮将结果追加到同一篇笔记。

## 方案选择

采用**后端直接写文件**方案：FastAPI 服务与 Obsidian 运行在同一台机器上，Python 直接将 `.md` 文件写入 Obsidian vault 目录。无需额外插件或依赖。

## 笔记结构

文件命名：`YYYY-MM-DD-<video_id>.md`，保存在 vault 根目录。

```markdown
---
source: https://www.douyin.com/video/<video_id>
date: YYYY-MM-DD
---

# 原始文案

语音识别提取的原始文字内容...

# AI 处理结果

## 总结要点 · Claude Sonnet 4.6 · 2026-02-21 14:30

AI 生成的内容...

## 改写文案 · DeepSeek V3 · 2026-02-21 14:35

另一次 AI 处理的内容...
```

- 提取完成后自动写入「原始文案」部分（创建文件）
- 每次点击「保存到 Obsidian」追加新的 `##` 小节，包含操作类型、模型名称、时间戳
- 同一视频多次 AI 处理，追加到同一文件末尾

## 配置

`config.yaml` 新增：

```yaml
obsidian:
  vault_path: "E:/workspace/obsidian"
```

## 后端 API

### 新增端点

`POST /api/obsidian/save`

**请求体：**

```json
{
  "video_url": "https://www.douyin.com/video/7576176402043587883",
  "transcript": "原始文案内容",
  "ai_result": "AI处理结果",
  "action": "summarize",
  "model_name": "Claude Sonnet 4.6"
}
```

`transcript` 为必填字段（创建文件时需要）；`ai_result`、`action`、`model_name` 为可选字段（追加时传入）。

**逻辑：**

1. 从 `video_url` 提取 video_id，生成文件名 `YYYY-MM-DD-<video_id>.md`
2. 若文件不存在 → 创建文件，写入 frontmatter + `# 原始文案` 部分
3. 若传入 `ai_result` → 追加新的 `## <action> · <model_name> · <时间戳>` 小节

### 新增文件

`services/obsidian_writer.py`：封装文件创建与追加逻辑，`app.py` 仅增加一个路由。

## 前端改动

### 1. 提取完成后自动保存

`/api/extract` 成功返回后，前端立即调用 `/api/obsidian/save`（传入 `video_url` + `transcript`），在提取状态栏显示「已保存到 Obsidian」。

### 2. AI 结果区新增按钮

在现有「复制」按钮旁新增「保存到 Obsidian」按钮，点击后调用 `/api/obsidian/save`（传入 `video_url` + `ai_result` + `action` + `model_name`）。按钮短暂变为「已保存 ✓」后恢复原状。

```
┌─ AI 处理结果 ──────────────────────────────────┐
│  AI 生成内容...                                  │
│                          [复制] [保存到 Obsidian] │
└──────────────────────────────────────────────────┘
```

## 文件变更清单

| 操作 | 文件 |
|------|------|
| 新增 | `services/obsidian_writer.py` |
| 新增 | `tests/test_obsidian_writer.py` |
| 修改 | `app.py`（新增路由 + 导入） |
| 修改 | `config.yaml`（新增 obsidian 配置块） |
| 修改 | `static/index.html`（自动保存 + 追加按钮） |

## 非功能需求

- vault_path 不存在时，API 返回 500 并附带清晰错误信息
- 文件写入失败不影响主流程（提取和 AI 处理仍正常返回结果）
- 不新增 Python 依赖（仅使用标准库文件操作）
