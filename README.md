# download-video-cobalt-ytdlp

Download an online video with the local cobalt API first, then yt-dlp fallbacks that get past YouTube bot checks. Built as a reusable skill for AI agents.

## What it does

- Tries the cobalt API first (`POST /` returns a tunnel or redirect URL).
- Falls back to yt-dlp with the TV client and a Node JS runtime for full 1080p formats.
- Falls back again to the yt-dlp Android client, which gives 360p only.
- Verifies every file with `ffprobe` before handing it over. A 0 byte file never counts as a download.

## Files

- `SKILL.md` — the skill itself, written for an AI agent to follow.
- `skill.yaml` — the skill descriptor (name, title, description, category).
- `scripts/download_video.py` — one-call helper that runs the whole fallback chain and prints a JSON summary. Run `python3 scripts/download_video.py --check` to confirm the tools are ready without downloading anything.

## Quick use

```sh
python3 scripts/download_video.py "https://www.youtube.com/watch?v=VIDEO_ID"
```

Environment overrides: `COBALT_API_URL`, `YTDLP`, `OUTDIR`.

## Background

Written 2026-11-29 after a real case: cobalt resolved a YouTube link but its tunnel returned 0 bytes, yt-dlp with default settings hit YouTube's "Sign in to confirm you're not a bot" check, the Android client only gave 360p, and the TV client plus Node finally produced 1080p.

## License

MIT.
