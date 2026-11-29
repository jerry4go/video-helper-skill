# Download online video with cobalt and yt-dlp

## When to use

- Use this skill when the user sends a link to a video and asks you to download it, or when you need a local copy of an online video for editing, study or archiving.

- Use it for YouTube links and for links from other platforms that cobalt supports, such as Instagram, TikTok, X, SoundCloud, Reddit, Vimeo and VK.

- Do not use it to download paid or non-public content. Only download content that is free and publicly accessible.

## Check the tools first

- Check that the local cobalt API answers before you use it. Run `curl -s -m 10 -o /dev/null -w '%{http_code}\n' http://localhost:9000/` and expect 200.

- If cobalt does not answer, start it from `~/workspace/cobalt/api` with `API_URL=http://localhost:9000 nohup node src/cobalt > ~/workspace/cobalt/cobalt-api.log 2>&1 &` and wait a few seconds. `API_URL` is the only required variable.

- Check that yt-dlp exists at `~/workspace/bin/yt-dlp` and that `node` is on PATH. Run `~/workspace/bin/yt-dlp --version` and `node --version` to confirm.

- If yt-dlp is missing, fetch the standalone binary from `https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp`, save it to `~/workspace/bin/yt-dlp` and run `chmod +x` on it.

## Try cobalt first

- Send the link to the cobalt API with `curl -s -m 120 -X POST http://localhost:9000/ -H 'Content-Type: application/json' -H 'Accept: application/json' -d '{"url":"<link>"}'`.

- Read the reply. A `tunnel` status carries a download `url` and a `filename`. A `redirect` status carries a direct upstream `url`. A `picker` status means the link offers several items, so ask the user which one they want instead of guessing.

- Download the tunnel or redirect URL to `~/workspace/your_files/` under the filename cobalt returned.

- Check the downloaded file before you do anything else. Run `ffprobe` on it and confirm the size is above zero, the duration looks right and the resolution matches what was asked for.

- If the file is 0 bytes, treat the download as failed and move to the yt-dlp routes below. Never hand a 0 byte file to the user.

## Get 1080p from YouTube with yt-dlp

- Use this route when cobalt returns an empty file, or when the user asked for a specific quality such as 1080p.

- List the formats first with `~/workspace/bin/yt-dlp --js-runtimes node --extractor-args "youtube:player_client=tv,web_embedded;player_skip=webpage" --force-ipv4 -F "<link>"`.

- Pick the format you need from that list. For 1080p combined video and audio, use `-f 301` when it is listed. For a general 1080p download, use `-f "bestvideo[height<=1080]+bestaudio/best[height<=1080]"` with `--merge-output-format mp4`.

- Run the download into `~/workspace/your_files/` with `-o "%(title)s-1080p.%(ext)s"` or a similar clear name.

- Verify the file with `ffprobe` and confirm the width is 1920 and the height is 1080 before you report success.

## Fall back to the Android client

- Use this route when the TV client route fails or returns no usable formats.

- Run `~/workspace/bin/yt-dlp --extractor-args "youtube:player_client=android" -f "bestvideo[height<=1080]+bestaudio/best[height<=1080]" --merge-output-format mp4 -o "%(title)s.%(ext)s" "<link>"`.

- Expect only 360p from this route. YouTube serves the Android client a single combined 360p format, so say plainly that the result is 360p and why.

- Verify the file with `ffprobe` the same way as above before you hand it over.

## Diagnose the common failures

- An empty tunnel file from cobalt, or a yt-dlp error that says `Sign in to confirm you're not a bot`, means YouTube flagged the machine IP as a data center address. The video itself is usually fine, so switch routes instead of retrying the same one.

- A yt-dlp warning that no JavaScript runtime could be found means the extraction is incomplete and some formats will be missing. Add `--js-runtimes node` and retry.

- A format list that shows only 360p means the client you used is limited by SABR streaming. Switch to the TV client route above to get the full format list.

- A `picker` reply from cobalt means the link holds more than one item. Ask the user which item they want.

## Use the helper script

- Run `scripts/download_video.py` from this skill folder when you want the whole fallback chain in one call. It tries cobalt first, then the yt-dlp TV route, then the yt-dlp Android route, and it verifies the result.

- Call it as `python3 ~/workspace/custom-skills/download-video-cobalt-ytdlp/scripts/download_video.py "<link>"`.

- Override the defaults with environment variables when the setup differs. Set `COBALT_API_URL` for a cobalt instance on another address, `YTDLP` for a yt-dlp binary elsewhere, and `OUTDIR` for a different output folder.

- Run it with `--check` first when you only want to confirm the tools are ready. It checks that cobalt answers and that yt-dlp and node run, and it downloads nothing.

## Hand the file over

- Save every finished download under `~/workspace/your_files/` so the user can find it.

- Attach the file in your reply with its own line in the form `![<filename>](sandbox://workspace/your_files/<filename>)`.

- Say the duration, the size and the resolution in plain words, and say which route produced the file.

- If the result is 360p while the user asked for 1080p, say so in the same message and name the reason in one sentence.

## Available connectors

- [Github Pat](~/workspace/custom-connectors/custom.github-pat/CONNECTOR.md) for creating GitHub repositories and pushing files with a classic personal access token, which the GitHub App connection cannot do.

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Websites

- [cobalt on GitHub](https://github.com/imputnet/cobalt) for the cobalt source, its API docs and its Docker image.

- [yt-dlp on GitHub](https://github.com/yt-dlp/yt-dlp) for yt-dlp releases, the extractor options and the FAQ on YouTube bot checks.

- [yt-dlp PO Token Guide](https://github.com/yt-dlp/yt-dlp/wiki/PO-Token-Guide) for the proof of origin token setup when the client routes stop working.

## Alternatives for better results

- Ask the user for browser cookies from a signed in YouTube session when every route fails. Cookies are the most reliable fix across reports, and they need a file the user exports, passed with `--cookies cookies.txt`.

- Try a PO Token provider when cookies are not an option. It needs the bgutil plugin and a Node runtime, and reports differ on how far it gets on a flagged IP.

- Route the download through a residential exit IP when the data center IP stays blocked. A home connection or a mobile hotspot often works where a server IP does not.
