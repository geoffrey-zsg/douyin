import glob
import os
import tempfile
import yaml
import yt_dlp


def _load_downloader_config() -> dict:
    with open("config.yaml", "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    return config.get("downloader", {})


def extract_audio(url: str) -> str:
    """
    Download audio-only from a Douyin URL.
    Returns the path to the downloaded audio file.
    Caller is responsible for deleting the file.
    """
    dl_config = _load_downloader_config()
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
        "proxy": "",  # 不使用系统代理，抖音需要直连
    }

    cookie_file = dl_config.get("cookie_file", "").strip()
    if cookie_file and os.path.exists(cookie_file):
        ydl_opts["cookiefile"] = cookie_file
    elif dl_config.get("cookies_from_browser", "").strip():
        ydl_opts["cookiesfrombrowser"] = (dl_config["cookies_from_browser"].strip(),)

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.extract_info(url, download=True)

    files = glob.glob(os.path.join(tmp_dir, "*"))
    if not files:
        raise RuntimeError(f"No audio file found after download in {tmp_dir}")

    return files[0]
