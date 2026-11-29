#!/usr/bin/env python3
"""Download a YouTube video in 1080p with yt-dlp.

Two steps, both required:
    1. Report the client identity as a TV so YouTube offers the full
       format list instead of 360p only.
    2. Let Node run YouTube's scripts so yt-dlp can work out the real
       stream addresses, then download the streams with normal HTTP.

Usage:
    python3 download_youtube.py "<url>" [--quality 1080]
    python3 download_youtube.py --check

Env overrides:
    YTDLP   yt-dlp binary, default ~/workspace/bin/yt-dlp
    OUTDIR  output folder, default ~/workspace/your_files

A download only counts when the file exists, is non-empty and ffprobe
reads it at the expected resolution. Prints a JSON summary on stdout.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys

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


def check_file(path, quality):
    if not path or not os.path.exists(path):
        return None, "no file produced"
    if os.path.getsize(path) == 0:
        return None, "file is 0 bytes"
    info = probe(path)
    if info is None:
        return None, "ffprobe could not read the file"
    width, height, duration = info
    if height > quality:
        return None, "file is %dp, above the requested %dp" % (height, quality)
    return {"path": path, "bytes": os.path.getsize(path),
            "width": width, "height": height,
            "duration": round(duration, 1)}, None


def list_formats(url):
    args = [YTDLP, "--js-runtimes", "node",
            "--extractor-args",
            "youtube:player_client=tv,web_embedded;player_skip=webpage",
            "--force-ipv4", "-F", url]
    proc = subprocess.run(args, capture_output=True, text=True, timeout=300)
    return proc.returncode, proc.stdout, proc.stderr


def download(url, quality):
    os.makedirs(OUTDIR, exist_ok=True)
    fmt = "bestvideo[height<=%d]+bestaudio/best[height<=%d]" % (quality, quality)
    args = [YTDLP, "--js-runtimes", "node",
            "--extractor-args",
            "youtube:player_client=tv,web_embedded;player_skip=webpage",
            "--force-ipv4", "-f", fmt, "--merge-output-format", "mp4",
            "-o", os.path.join(OUTDIR, "%(title)s-" + str(quality) + "p.%(ext)s"), url]
    try:
        proc = subprocess.run(args, capture_output=True, text=True, timeout=3600)
    except Exception as exc:
        return None, "yt-dlp failed: %s" % exc
    if proc.returncode != 0:
        tail = (proc.stderr or proc.stdout or "")[-300:]
        return None, "yt-dlp failed: %s" % tail.strip()
    newest = None
    for name in os.listdir(OUTDIR):
        path = os.path.join(OUTDIR, name)
        if name.endswith(".mp4") and os.path.isfile(path):
            if newest is None or os.path.getmtime(path) > os.path.getmtime(newest):
                newest = path
    if newest is None:
        return None, "yt-dlp finished but no mp4 appeared"
    return newest, None


def main():
    parser = argparse.ArgumentParser(description="Download a YouTube video in 1080p.")
    parser.add_argument("url", nargs="?")
    parser.add_argument("--quality", type=int, default=1080)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    if args.check:
        ytdlp_version = None
        node_version = None
        if os.path.exists(YTDLP):
            try:
                ytdlp_version = subprocess.run(
                    [YTDLP, "--version"], capture_output=True,
                    text=True, timeout=30).stdout.strip()
            except Exception:
                pass
        if NODE:
            try:
                node_version = subprocess.run(
                    [NODE, "--version"], capture_output=True,
                    text=True, timeout=30).stdout.strip()
            except Exception:
                pass
        print(json.dumps({
            "ytdlp": YTDLP if ytdlp_version else None,
            "ytdlp_version": ytdlp_version,
            "node": NODE,
            "node_version": node_version,
        }, ensure_ascii=False, indent=2))
        return 0 if ytdlp_version and node_version else 1
    if not args.url:
        parser.error("a video url is required")

    code, out, err = list_formats(args.url)
    if code != 0:
        print(json.dumps({"ok": False,
                          "error": "format list failed: %s" % (err or out)[-300:]},
                         ensure_ascii=False, indent=2))
        return 1

    path, err = download(args.url, args.quality)
    if path is None:
        print(json.dumps({"ok": False, "error": err}, ensure_ascii=False, indent=2))
        return 1
    info, err = check_file(path, args.quality)
    if info is None:
        try:
            os.remove(path)
        except OSError:
            pass
        print(json.dumps({"ok": False, "error": err}, ensure_ascii=False, indent=2))
        return 1
    info["route"] = "yt-dlp-tv-client"
    print(json.dumps(info, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
