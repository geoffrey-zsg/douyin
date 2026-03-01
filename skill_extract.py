#!/usr/bin/env python3
"""
抖音视频文案提取 Skill CLI
用法: python skill_extract.py <抖音链接> [--format markdown|json|plain]

环境变量:
    SILICONFLOW_API_KEY: 硅基流动 API Key（必填）
    COOKIE_FILE: Cookie 文件路径，默认 cookies.txt
"""
import argparse
import asyncio
import json
import os
import sys

from dotenv import load_dotenv
from services.extractor import extract_audio
from services.transcriber import transcribe_audio

# 加载 .env 文件
load_dotenv()


def extract_url_from_text(text: str) -> str:
    """从文本中提取抖音链接"""
    import re
    patterns = [
        r'https?://v\.douyin\.com/[a-zA-Z0-9_-]+',
        r'https?://www\.douyin\.com/video/[a-zA-Z0-9_-]+',
        r'https?://www\.douyin\.com/jingxuan\?modal_id=[0-9]+',
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(0)
    return text.strip()


def format_transcript(transcript: str, format_type: str) -> str:
    """格式化文案输出"""
    # 处理可能的 JSON 格式响应
    if transcript.strip().startswith('{"text":"'):
        import json
        try:
            data = json.loads(transcript)
            transcript = data.get("text", transcript)
        except json.JSONDecodeError:
            pass

    if format_type == "plain":
        return transcript

    if format_type == "json":
        return json.dumps({
            "transcript": transcript,
            "word_count": len(transcript),
        }, ensure_ascii=False, indent=2)

    # markdown format with simple structure
    lines = transcript.split('\n')
    paragraphs = []
    current_para = []

    for line in lines:
        line = line.strip()
        if not line:
            if current_para:
                paragraphs.append(' '.join(current_para))
                current_para = []
        else:
            current_para.append(line)

    if current_para:
        paragraphs.append(' '.join(current_para))

    # Build markdown output
    result = ["# 视频文案\n"]

    for i, para in enumerate(paragraphs[:3], 1):
        result.append(f"## 段落 {i}")
        result.append(para)
        result.append("")

    if len(paragraphs) > 3:
        result.append("## 后续内容")
        result.append('\n\n'.join(paragraphs[3:]))

    result.append(f"\n---\n*字数: {len(transcript)}*")

    return '\n'.join(result)


async def extract_douyin_transcript(url: str, format_type: str = "markdown") -> str:
    """
    提取抖音视频文案

    Args:
        url: 抖音视频链接（支持短链和长链）
        format_type: 输出格式 (markdown|json|plain)

    Returns:
        格式化后的文案
    """
    clean_url = extract_url_from_text(url)

    api_key = os.getenv("SILICONFLOW_API_KEY")
    if not api_key:
        raise ValueError("请设置环境变量 SILICONFLOW_API_KEY")

    audio_path = None
    try:
        audio_path = await extract_audio(clean_url)
        transcript = transcribe_audio(audio_path, api_key=api_key)
        return format_transcript(transcript, format_type)
    finally:
        if audio_path and os.path.exists(audio_path):
            os.unlink(audio_path)
            parent = os.path.dirname(audio_path)
            try:
                os.rmdir(parent)
            except OSError:
                pass


def main():
    parser = argparse.ArgumentParser(
        description="抖音视频文案提取工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python skill_extract.py "https://v.douyin.com/xxxxx"
  python skill_extract.py "https://v.douyin.com/xxxxx" --format json
  python skill_extract.py "复制链接 7.48 复制..." --format plain
        """
    )
    parser.add_argument("url", help="抖音视频链接（支持从分享文本中自动提取）")
    parser.add_argument(
        "--format", "-f",
        choices=["markdown", "json", "plain"],
        default="markdown",
        help="输出格式 (默认: markdown)"
    )
    parser.add_argument(
        "--cookie-file", "-c",
        default=None,
        help="Cookie 文件路径 (默认: 从 config.yaml 读取)"
    )

    args = parser.parse_args()

    # 允许通过参数覆盖 cookie 路径
    if args.cookie_file:
        import yaml
        config_path = "config.yaml"
        if os.path.exists(config_path):
            with open(config_path, "r", encoding="utf-8") as f:
                config = yaml.safe_load(f)
            config["downloader"]["cookie_file"] = args.cookie_file
            with open(config_path, "w", encoding="utf-8") as f:
                yaml.dump(config, f, allow_unicode=True)

    try:
        result = asyncio.run(extract_douyin_transcript(args.url, args.format))
        print(result)
    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
