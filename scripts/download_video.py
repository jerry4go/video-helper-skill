#!/usr/bin/env python3
"""Download an online video: cobalt API first, then yt-dlp fallbacks.

Usage:
    python3 download_video.py "<url>" [--quality 1080]
    python3 download_video.py --check

Env overrides:
    COBALT_API_URL  cobalt API base, default http://localhost:9000
    YTDLP           yt-dlp binary, default ~/workspace/bin/yt-dlp
    OUTDIR          output folder, default ~/workspace/your_files

Routes, in order:
    1. cobalt API POST / -> tunnel or redirect URL, download it.
    2. yt-dlp TV client (tv,web_embedded) + node JS runtime -> full formats.
    3. yt-dlp Android client -> 360p only, last resort.
A route only counts when the file exists, is non-empty and ffprobe reads it.
Prints a JSON summary on stdout.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
import urllib.error

COBALT_API_URL = os.environ.get("COBALT_API_URL", "http://localhost:9000").rstrip("/")
YTDLP = os.environ.get("YTDLP", os.path.expanduser("~/workspace/bin/yt-dlp"))
OUTDIR = os.environ.get("OUTDIR", os.path.expanduser("~/workspace/your_files"))
NODE = shutil.which("node")


def probe(path):
    """Return (width, height, duration) or None when ffprobe cannot read it."""
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries",
             "stream=width,height,codec_type", "-show_entries",
             "format=duration", "-of", "json", path],
            capture_output=True, text=True, timeout=60)
        data = json.loads(out.stdout or "{}")
    except Exception:
        return None
    width = height = 0
    for stream in data.get("streams", []):
        if stream.get("codec_type") == "video":
            width = stream.get("width", 0)
            height = stream.get("height", 0)
    try:
        duration = float(data.get("format", {}).get("duration", 0) or 0)
    except (TypeError, ValueError):
        duration = 0
    if not width or not duration:
        return None
    return width, height, duration


def check_file(path):
    if not path or not os.path.exists(path):
        return None
    if os.path.getsize(path) == 0:
        return None
    info = probe(path)
    if info is None:
        return None
    width, height, duration = info
    return {"path": path, "bytes": os.path.getsize(path),
            "width": width, "height": height, "duration": round(duration, 1)}


def cobalt_check():
    try:
        with urllib.request.urlopen(COBALT_API_URL + "/", timeout=10) as resp:
            return resp.status == 200
    except Exception:
        return False


def cobalt_download(url):
    req = urllib.request.Request(
        COBALT_API_URL + "/", method="POST",
        data=json.dumps({"url": url}).encode(),
        headers={"Content-Type": "application/json", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.load(resp)
    except Exception as exc:
        return None, "cobalt request failed: %s" % exc
    status = data.get("status")
    if status == "picker":
        return None, "cobalt returned a picker, needs the user to choose an item"
    dl_url = data.get("url")
    filename = data.get("filename") or "download.mp4"
    if not dl_url:
        return None, "cobalt gave no download url: %s" % json.dumps(data)[:200]
    filename = re.sub(r'[<>:"/\\|?*]', "_", filename)
    path = os.path.join(OUTDIR, filename)
    os.makedirs(OUTDIR, exist_ok=True)
    try:
        req = urllib.request.Request(dl_url, headers={"User-Agent": "curl/8.5.0"})
        with urllib.request.urlopen(req, timeout=900) as resp, open(path, "wb") as f:
            shutil.copyfileobj(resp, f, length=1024 * 1024)
    except Exception as exc:
        return None, "cobalt download failed: %s" % exc
    return path, None


def ytdlp_download(url, quality, client):
    os.makedirs(OUTDIR, exist_ok=True)
    fmt = "bestvideo[height<=%d]+bestaudio/best[height<=%d]" % (quality, quality)
    args = [YTDLP, "--js-runtimes", "node", "--force-ipv4",
            "--extractor-args",
            "youtube:player_client=%s;player_skip=webpage" % client,
            "-f", fmt, "--merge-output-format", "mp4",
            "-o", os.path.join(OUTDIR, "%(title)s.%(ext)s"), url]
    if client == "android":
        args = [YTDLP, "--extractor-args", "youtube:player_client=android",
                "-f", fmt, "--merge-output-format", "mp4",
                "-o", os.path.join(OUTDIR, "%(title)s.%(ext)s"), url]
    try:
        proc = subprocess.run(args, capture_output=True, text=True, timeout=3600)
    except Exception as exc:
        return None, "yt-dlp %s failed: %s" % (client, exc)
    if proc.returncode != 0:
        tail = (proc.stderr or proc.stdout or "")[-300:]
        return None, "yt-dlp %s failed: %s" % (client, tail.strip())
    for name in sorted(os.listdir(OUTDIR), key=lambda n: os.path.getmtime(os.path.join(OUTDIR, n)), reverse=True):
        if name.endswith(".mp4"):
            return os.path.join(OUTDIR, name), None
    return None, "yt-dlp %s finished but no mp4 appeared" % client


def main():
    parser = argparse.ArgumentParser(description="Download an online video.")
    parser.add_argument("url", nargs="?")
    parser.add_argument("--quality", type=int, default=1080)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    if args.check:
        print(json.dumps({
            "cobalt_up": cobalt_check(),
            "cobalt_api_url": COBALT_API_URL,
            "ytdlp": YTDLP if os.path.exists(YTDLP) else None,
            "node": NODE,
        }, ensure_ascii=False, indent=2))
        return 0
    if not args.url:
        parser.error("a video url is required")

    attempts = []
    path, err = cobalt_download(args.url)
    if path:
        info = check_file(path)
        if info:
            info["route"] = "cobalt"
            print(json.dumps(info, ensure_ascii=False, indent=2))
            return 0
        err = "cobalt file failed verification, discarding"
        try:
            os.remove(path)
        except OSError:
            pass
    attempts.append({"route": "cobalt", "error": err})

    for client in ("tv,web_embedded", "android"):
        path, err = ytdlp_download(args.url, args.quality, client)
        if path:
            info = check_file(path)
            if info:
                info["route"] = "yt-dlp-%s" % client
                print(json.dumps(info, ensure_ascii=False, indent=2))
                return 0
            err = "yt-dlp %s file failed verification, discarding" % client
            try:
                os.remove(path)
            except OSError:
                pass
        attempts.append({"route": "yt-dlp-%s" % client, "error": err})

    print(json.dumps({"ok": False, "attempts": attempts}, ensure_ascii=False, indent=2))
    return 1


if __name__ == "__main__":
    sys.exit(main())
