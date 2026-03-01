import asyncio
import os
import re
import subprocess
import sys
import tempfile

import httpx
import yaml
from playwright.async_api import async_playwright


def extract_douyin_url(text: str) -> str:
    """
    从用户复制的抖音分享文本中提取干净的视频URL。
    支持格式如：https://v.douyin.com/xxxxx 或 https://www.douyin.com/video/xxxxx
    """
    # 匹配抖音短链接 v.douyin.com
    short_url_pattern = r'https?://v\.douyin\.com/[a-zA-Z0-9_-]+'
    # 匹配抖音长链接 www.douyin.com/video/
    long_url_pattern = r'https?://www\.douyin\.com/video/[a-zA-Z0-9_-]+'
    # 匹配精选页面链接 jingxuan?modal_id=xxx
    jingxuan_pattern = r'https?://www\.douyin\.com/jingxuan\?modal_id=[0-9]+'

    for pattern in [short_url_pattern, long_url_pattern, jingxuan_pattern]:
        match = re.search(pattern, text)
        if match:
            return match.group(0)

    return text.strip()


def _load_downloader_config() -> dict:
    with open("config.yaml", "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    return config.get("downloader", {})


def _parse_netscape_cookies(cookie_file: str) -> list:
    """Parse Netscape format cookie file into Playwright cookie dicts."""
    cookies = []
    with open(cookie_file, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) < 7:
                continue
            domain, _, path, secure, expires, name, value = parts[:7]
            if not name:
                continue
            cookie: dict = {
                "name": name,
                "value": value,
                "domain": domain,
                "path": path,
                "secure": secure.upper() == "TRUE",
            }
            try:
                exp = int(expires)
                if exp > 0:
                    cookie["expires"] = float(exp)
            except ValueError:
                pass
            cookies.append(cookie)
    return cookies


async def _get_video_url_via_browser(url: str, cookie_file: str) -> str:
    """
    Launch headless Chromium, load Douyin cookies, navigate to the video page,
    and intercept the video CDN URL from the aweme detail API response.
    Must be called with asyncio.run() from a fresh subprocess on Windows.
    """
    video_url = None
    aweme_id = None

    # 从 URL 中提取 aweme_id
    # 格式1: https://www.douyin.com/video/7611730489371528475
    video_match = re.search(r'/video/([0-9]+)', url)
    if video_match:
        aweme_id = video_match.group(1)
    # 格式2: https://www.douyin.com/jingxuan?modal_id=7611730489371528475
    modal_match = re.search(r'modal_id=([0-9]+)', url)
    if modal_match:
        aweme_id = modal_match.group(1)

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--disable-web-security",
                "--disable-features=IsolateOrigins,site-per-process",
                "--disable-site-isolation-trials",
                "--disable-dev-shm-usage",
                "--disable-gpu",
                "--no-sandbox",
                "--disable-setuid-sandbox",
            ],
        )
        context = await browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
            locale="zh-CN",
            timezone_id="Asia/Shanghai",
            viewport={"width": 1920, "height": 1080},
            screen={"width": 1920, "height": 1080},
        )

        # 添加反检测脚本
        await context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
            Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]});
            Object.defineProperty(navigator, 'languages', {get: () => ['zh-CN', 'zh', 'en']});
            Object.defineProperty(navigator, 'platform', {get: () => 'Win32'});
            window.chrome = { runtime: {} };
        """)

        if cookie_file and os.path.exists(cookie_file):
            cookies = _parse_netscape_cookies(cookie_file)
            if cookies:
                await context.add_cookies(cookies)

        page = await context.new_page()

        async def handle_response(response):
            nonlocal video_url
            if video_url:
                return
            url = response.url
            # 支持多种API端点获取视频信息
            if not any(x in url for x in ["aweme/detail", "aweme/related", "aweme/favorite"]):
                return
            try:
                data = await response.json()
                # 尝试多种数据结构
                aweme = None
                if "aweme_detail" in data:
                    aweme = data.get("aweme_detail")
                elif "aweme_list" in data and data["aweme_list"]:
                    aweme = data["aweme_list"][0]
                elif "data" in data and isinstance(data["data"], list) and data["data"]:
                    aweme = data["data"][0]

                if not aweme:
                    return
                url_list = (
                    aweme.get("video", {})
                    .get("play_addr", {})
                    .get("url_list", [])
                )
                if url_list:
                    video_url = url_list[0]
            except Exception:
                pass

        page.on("response", handle_response)

        try:
            await page.goto(
                "https://www.douyin.com", wait_until="domcontentloaded", timeout=20000
            )
        except Exception:
            pass
        await page.wait_for_timeout(2000)

        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
        except Exception:
            pass

        # 如果访问短链接后被重定向到精选页，提取 modal_id 再访问视频详情页
        if not aweme_id and "modal_id=" in page.url:
            modal_match = re.search(r'modal_id=([0-9]+)', page.url)
            if modal_match:
                aweme_id = modal_match.group(1)

        # 如果已知 aweme_id，访问视频详情页以获取详细信息
        if aweme_id:
            video_page_url = f"https://www.douyin.com/video/{aweme_id}"
            try:
                await page.goto(video_page_url, wait_until="domcontentloaded", timeout=30000)
            except Exception:
                pass

        await page.wait_for_timeout(5000)
        await browser.close()

    if not video_url:
        raise RuntimeError(
            "无法从抖音页面提取视频地址。可能原因：\n"
            "1. cookies.txt 中的登录 Cookie 已过期，请重新导出\n"
            "2. 该视频仅限 App 查看（无法通过网页提取）\n"
            "3. 视频已被删除或设为私密"
        )

    return video_url


# ---------------------------------------------------------------------------
# Subprocess wrapper — avoids Windows asyncio SelectorEventLoop limitation.
# uvicorn (especially with reload=True) may run on SelectorEventLoop which
# does NOT support asyncio.create_subprocess_exec.  Running Playwright in a
# fresh child process via subprocess.run() sidesteps the issue entirely.
# ---------------------------------------------------------------------------

_BROWSER_WORKER_CODE = """\
import sys, asyncio
sys.path.insert(0, sys.argv[3])
from services.extractor import _get_video_url_via_browser
try:
    result = asyncio.run(_get_video_url_via_browser(sys.argv[1], sys.argv[2]))
    print(result)
except Exception as exc:
    import sys as _sys
    print(exc, file=_sys.stderr)
    _sys.exit(1)
"""


def _subprocess_get_video_url(url: str, cookie_file: str) -> str:
    """
    Spawn a fresh Python process that runs _get_video_url_via_browser via
    asyncio.run().  The child process always gets a fresh ProactorEventLoop
    (Python 3.8+ Windows default) so Playwright can launch Chromium.
    This function is synchronous and is called via asyncio.to_thread().
    """
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    proc = subprocess.run(
        [sys.executable, "-c", _BROWSER_WORKER_CODE, url, cookie_file, project_root],
        capture_output=True,
        timeout=120,
    )
    encoding = sys.stdout.encoding or "utf-8"
    if proc.returncode != 0:
        err = (proc.stderr or b"").decode(encoding, errors="replace").strip()
        err = err or "Browser subprocess exited with no output"
        raise RuntimeError(err)
    return (proc.stdout or b"").decode(encoding, errors="replace").strip()


def _ffmpeg_to_mp3(video_path: str, mp3_path: str) -> bool:
    """Run ffmpeg synchronously. Returns True on success."""
    try:
        result = subprocess.run(
            [
                "ffmpeg", "-i", video_path,
                "-vn", "-acodec", "mp3", "-ab", "128k", "-y", mp3_path,
            ],
            capture_output=True,
            timeout=60,
        )
        return result.returncode == 0 and os.path.exists(mp3_path)
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


async def _download_video(video_url: str, output_path: str) -> None:
    """Download video from CDN URL to output_path via async streaming."""
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        ),
        "Referer": "https://www.douyin.com/",
    }
    async with httpx.AsyncClient() as client:
        async with client.stream(
            "GET", video_url, headers=headers, follow_redirects=True, timeout=120
        ) as r:
            r.raise_for_status()
            with open(output_path, "wb") as f:
                async for chunk in r.aiter_bytes(chunk_size=8192):
                    f.write(chunk)


async def extract_audio(url: str) -> str:
    """
    Extract audio from a Douyin video URL using a headless browser (subprocess).
    Returns path to an mp3 file (if ffmpeg available) or an mp4 file.
    Caller is responsible for deleting the file and its parent temp directory.
    """
    # 从用户复制的文本中提取干净的抖音URL
    clean_url = extract_douyin_url(url)

    dl_config = _load_downloader_config()
    cookie_file = dl_config.get("cookie_file", "").strip()

    # Run browser in a subprocess via thread pool — works on any event loop type
    video_url = await asyncio.to_thread(_subprocess_get_video_url, clean_url, cookie_file)

    tmp_dir = tempfile.mkdtemp()
    video_path = os.path.join(tmp_dir, "video.mp4")
    await _download_video(video_url, video_path)

    mp3_path = os.path.join(tmp_dir, "audio.mp3")
    success = await asyncio.to_thread(_ffmpeg_to_mp3, video_path, mp3_path)
    if success:
        os.unlink(video_path)
        return mp3_path

    # ffmpeg unavailable or failed — Whisper API accepts mp4 directly
    return video_path
