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

    files = glob.glob(os.path.join(tmp_dir, "*"))
    if not files:
        raise RuntimeError(f"No audio file found after download in {tmp_dir}")

    return files[0]
