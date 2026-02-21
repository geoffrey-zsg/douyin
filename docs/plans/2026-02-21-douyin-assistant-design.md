# 抖音视频文案助手 - 设计文档

**日期：** 2026-02-21
**状态：** 已批准

## 概述

一个本地运行的 Web 工具，接受抖音视频链接，提取视频文案，并通过多种 AI 模型对文案进行总结、改写或二次创作。

## 架构

### 技术栈

| 层级 | 技术 | 用途 |
|---|---|---|
| 后端 | Python 3.10+ + FastAPI | HTTP 服务、API 路由 |
| 前端 | 单页 HTML + 原生 JS | 用户界面 |
| 视频处理 | yt-dlp | 仅提取音频（MP3） |
| 语音识别 | 硅基流动 Whisper API | 云端中文语音识别 |
| AI 处理 | LiteLLM | 统一多模型调用接口 |

### 文件结构

```
douyin/
├── app.py              # FastAPI 主程序（启动入口）
├── requirements.txt    # Python 依赖
├── config.yaml         # 模型列表配置
├── .env.example        # API 密钥模板
└── static/
    └── index.html      # 单页前端（内含 CSS/JS）
```

### 启动方式

```bash
pip install -r requirements.txt
python app.py
# 访问 http://localhost:8000
```

## 数据流

```
用户输入抖音链接
    ↓
yt-dlp 仅提取音频（临时 MP3 文件，约 1-2MB/分钟）
    ↓
硅基流动 Whisper large-v3 API 云端语音识别
    ↓
返回原始文案（删除临时音频文件）
    ↓
用户选择 AI 模型 + 操作类型（总结/改写/二创）
    ↓
LiteLLM 调用对应模型 API（流式输出）
    ↓
页面实时显示结果（打字机效果）
```

## 前端设计

### 页面布局（三区结构）

```
┌─────────────────────────────────────────────┐
│  抖音视频文案助手                             │
├─────────────────────────────────────────────┤
│ [1] 视频链接输入区                            │
│     输入框 + [提取文案] 按钮                  │
│     进度提示：下载中 → 识别中 → 完成          │
├─────────────────────────────────────────────┤
│ [2] 原始文案展示区               [复制]       │
│     文本框（可编辑）                          │
├─────────────────────────────────────────────┤
│ [3] AI 处理区                                │
│     模型下拉选择 + 操作按钮组                 │
│     [总结] [改写] [二创] + 自定义提示词        │
│     [执行] 按钮                              │
│     结果展示（流式打字机输出）   [复制]        │
├─────────────────────────────────────────────┤
│ [设置] 折叠面板                              │
│     各平台 API 密钥输入（存 localStorage）    │
└─────────────────────────────────────────────┘
```

## 模型支持

通过 `config.yaml` 配置，支持动态增删：

| 分类 | 模型 ID | 显示名称 |
|---|---|---|
| Anthropic | claude-sonnet-4-5 | Claude Sonnet |
| Anthropic | claude-haiku-3-5 | Claude Haiku |
| OpenAI | gpt-4o | GPT-4o |
| OpenAI | gpt-4o-mini | GPT-4o Mini |
| 国内 | deepseek/deepseek-chat | DeepSeek V3 |
| 国内 | openai/qwen-plus (通过阿里云) | 通义千问 Plus |
| Google | gemini/gemini-2.0-flash | Gemini 2.0 Flash |
| 语音识别 | siliconflow/whisper-large-v3 | SiliconFlow Whisper |

## API 密钥管理

- **方式 1（推荐）：** 页面「设置」面板中输入，存入浏览器 `localStorage`，随用随配
- **方式 2：** 项目根目录 `.env` 文件预设，服务启动时读取（优先级高于 localStorage）

## 后端 API 端点

| 方法 | 路径 | 功能 |
|---|---|---|
| POST | `/api/extract` | 接收抖音链接，提取文案 |
| POST | `/api/process` | 接收文案+模型+操作，返回流式 AI 结果 |
| GET | `/api/models` | 返回可用模型列表 |
| GET | `/` | 返回前端 HTML 页面 |

## 非功能需求

- 单命令启动（`python app.py`）
- 无需 GPU，本地普通配置电脑可运行
- 临时音频文件在识别完成后自动删除
- API 密钥不持久化到服务器端
