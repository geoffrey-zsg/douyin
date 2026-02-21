# 抖音视频文案助手

本地运行的 Web 工具。输入抖音视频链接，自动提取视频文案，然后用 AI 一键总结、改写或二次创作。

## 功能

- **视频文案提取**：无头浏览器加载抖音登录态，拦截视频地址，调用云端语音识别转文字
- **多模型 AI 处理**：支持 Claude、GPT、DeepSeek、通义千问、Gemini，页面上自由切换
- **三种处理模式**：总结要点 / 改写文案 / 二次创作，另有自定义提示词
- **流式输出**：AI 结果实时打字机效果显示
- **密钥管理**：支持页面 localStorage 或 `.env` 文件两种方式，密钥不上传服务器

## 环境要求

- Python 3.10+
- ffmpeg（可选，用于 mp4→mp3 转换；不安装时直接将 mp4 发给 Whisper）
- [硅基流动](https://siliconflow.cn) API Key（免费注册，用于语音识别）
- 至少一个 AI 模型的 API Key

## 安装

```bash
git clone https://github.com/<your-username>/douyin-assistant.git
cd douyin-assistant

pip install -r requirements.txt
python -m playwright install chromium
```

## 配置抖音 Cookie

抖音需要登录态才能提取视频。请按以下步骤导出 Cookie：

1. Chrome 安装扩展 [Get cookies.txt LOCALLY](https://chromewebstore.google.com/detail/get-cookiestxt-locally/cclelndahbckbenkjhflpdbgdldlbecc)
2. 打开 [douyin.com](https://www.douyin.com) 并**登录**
3. 点击扩展图标，选择「Export」，保存为 `cookies.txt`，放到项目根目录

> **注意**：`cookies.txt` 包含登录凭证，已加入 `.gitignore`，不会提交到仓库。

## 配置 API Key

**方式一（推荐）**：启动后在页面底部「设置」面板输入，保存到浏览器 localStorage。

**方式二**：复制 `.env.example` 为 `.env`，填入密钥：

```bash
cp .env.example .env
```

```env
SILICONFLOW_API_KEY=sk-...     # 必填，语音识别
ANTHROPIC_API_KEY=sk-ant-...   # Claude 系列
OPENAI_API_KEY=sk-...          # GPT 系列
DEEPSEEK_API_KEY=sk-...        # DeepSeek
DASHSCOPE_API_KEY=sk-...       # 通义千问
GEMINI_API_KEY=AIza...         # Gemini
```

## 启动

```bash
python app.py
```

打开浏览器访问 `http://localhost:8000`

## 使用方式

1. **粘贴抖音链接** — 支持 `https://www.douyin.com/video/xxx` 或 `https://v.douyin.com/xxx` 短链
2. **点击「提取文案」** — 后台启动无头浏览器，约 20-40 秒完成
3. **选择模型和操作** — 总结要点 / 改写文案 / 二次创作 / 自定义
4. **点击「执行」** — AI 结果流式显示

## 支持的 AI 模型

| 模型 | Provider | 需要的 Key |
|------|----------|-----------|
| Claude Sonnet 4.6 | Anthropic | `ANTHROPIC_API_KEY` |
| Claude Haiku 3.5 | Anthropic | `ANTHROPIC_API_KEY` |
| GPT-4o | OpenAI | `OPENAI_API_KEY` |
| GPT-4o Mini | OpenAI | `OPENAI_API_KEY` |
| DeepSeek V3 | DeepSeek | `DEEPSEEK_API_KEY` |
| 通义千问 Plus | 阿里云 | `DASHSCOPE_API_KEY` |
| Gemini 2.0 Flash | Google | `GEMINI_API_KEY` |

在 `config.yaml` 中可以自由增删模型。

## 常见问题

**提取失败 / Cookie 报错**

Cookie 有效期约 30-60 天，过期后重新导出 `cookies.txt` 即可。

**提示「该视频仅限 App 查看」**

部分视频被创作者设为仅 App 可见，无法通过网页提取。换一个视频试试。

**提取速度较慢**

无头浏览器初次启动需要 5-10 秒，加上下载和语音识别，整体约 20-40 秒，属正常范围。

**ffmpeg 未安装**

工具会直接将 mp4 发给 Whisper API（硅基流动支持视频格式），功能不受影响。安装 ffmpeg 可提高兼容性和节省传输体积。

## 运行测试

```bash
python -m pytest tests/ -v
```

## 技术栈

- **后端**：FastAPI + uvicorn
- **视频提取**：Playwright (Chromium) — 子进程模式，兼容 Windows asyncio 限制
- **音频下载**：httpx 异步流式
- **语音识别**：硅基流动 SenseVoiceSmall（OpenAI 兼容接口）
- **AI 处理**：LiteLLM（统一接口，Server-Sent Events 流式输出）
- **前端**：原生 HTML/CSS/JS 单页应用

## License

MIT
