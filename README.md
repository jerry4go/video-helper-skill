# video-helper-skill

Download an online video in high quality with yt-dlp. Built as a reusable skill for AI agents.

## How it works

Two steps, both required:

1. Report the client identity as a TV (`player_client=tv,web_embedded`) so the service offers the full format list. The default web client now gets only 360p through SABR streaming.
2. Let Node run the service's scripts so yt-dlp can work out the real stream addresses, then download the streams with normal HTTP.

## Files

- `SKILL.md` — the skill itself, written for an AI agent to follow.
- `skill.yaml` — the skill descriptor (name, title, description, category).
- `scripts/download_video.py` — one-call helper that lists the formats, downloads the best video at or below the quality asked for, and verifies the result. Run `python3 scripts/download_video.py --check` to confirm the tools are ready without downloading anything.

## Quick use

```sh
python3 scripts/download_video.py "https://www.youtube.com/watch?v=VIDEO_ID"
```

Environment overrides: `YTDLP`, `OUTDIR`.

## Background

Written 2026-11-29 after a real case: the default web client gave only 360p, and the TV client plus Node produced a verified 1920x1080 download.

## License

MIT.
