import os
from datetime import date as date_type, datetime
from typing import Optional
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
    today: Optional[date_type] = None,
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
    today: Optional[date_type] = None,
) -> str:
    """Append an AI result section to the existing note."""
    if today is None:
        today = date_type.today()
    if not os.path.isdir(vault_path):
        raise FileNotFoundError(f"Obsidian vault 路径不存在：{vault_path}")
    note_path = _get_note_path(vault_path, video_url, today)
    if not os.path.exists(note_path):
        raise FileNotFoundError(f"笔记文件不存在，请先提取文案：{note_path}")
    action_label = ACTION_LABELS.get(action, action)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    section = f"\n## {action_label} · {model_name} · {timestamp}\n\n{ai_result}\n"
    with open(note_path, "a", encoding="utf-8") as f:
        f.write(section)
    return note_path
