# Download online videos in high quality with yt-dlp

## When to use

- Use this skill when the user sends a YouTube link and asks you to download the video, or when you need a local copy of a YouTube video for editing, study or archiving.

- Use it when the goal is the best available quality, such as 1080p, not a low resolution preview.

- Do not use it to download paid or non-public content. Only download content that is free and publicly accessible.

## How it works

- YouTube serves different format lists to different clients. The default web client now gets only 360p through SABR streaming, while the TV client gets the full list up to 4K.

- yt-dlp needs an external JavaScript runtime to run YouTube's own scripts and work out the real stream addresses. Node is the runtime used here.

- The method has two parts. First, report the client identity as a TV so YouTube offers the full formats. Second, let Node decipher the stream addresses, then download the streams with normal HTTP.

## Check the tools first

- Check that yt-dlp exists and runs. Run `yt-dlp --version` and expect a version number.

- Check that Node is on PATH. Run `node --version` and expect a version number.

- If yt-dlp is missing, fetch the standalone binary from `https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp`, save it somewhere on PATH and run `chmod +x` on it.

- Keep yt-dlp updated. YouTube changes its checks often, and a new release may fix a failure you see today.

## List the formats first

- Run `yt-dlp --js-runtimes node --extractor-args "youtube:player_client=tv,web_embedded;player_skip=webpage" --force-ipv4 -F "<link>"`.

- Read the list. Look for the 1080p video formats and the matching audio formats before you download anything.

- When the list shows only 360p, the client you used is limited by SABR. Use the TV client command above to get the full list.

- When the list shows no formats at all, YouTube may have flagged the machine IP. See the diagnose section below.

## Download in 1080p

- Download with `yt-dlp --js-runtimes node --extractor-args "youtube:player_client=tv,web_embedded;player_skip=webpage" --force-ipv4 -f "bestvideo[height<=1080]+bestaudio/best[height<=1080]" --merge-output-format mp4 -o "%(title)s-1080p.%(ext)s" "<link>"`.

- When the format list names a combined 1080p format, such as 301, you can use `-f 301` instead for a simpler download.

- Save the file under `~/workspace/your_files/` or the folder the user asked for.

- Verify the file with `ffprobe` and confirm the width is 1920, the height is 1080, the duration looks right and the size is above zero before you report success.

## Use the helper script

- Run `scripts/download_video.py` from this skill folder when you want the whole flow in one call. It lists the formats, downloads the best video at or below the quality you asked for, and verifies the result.

- Call it as `python3 ~/workspace/custom-skills/video-helper-skill/scripts/download_video.py "<link>"`.

- Pass `--quality 720` when the user asked for 720p instead of 1080p.

- Override the defaults with environment variables when the setup differs. Set `YTDLP` for a yt-dlp binary elsewhere and `OUTDIR` for a different output folder.

- Run it with `--check` first when you only want to confirm the tools are ready. It checks that yt-dlp and Node run, and it downloads nothing.

## Set up a PO Token provider

- Use this when the IP is flagged and cookies are not an option. A PO Token needs no account and no login.

- Clone the provider repo and build its server with `git clone --single-branch --branch 2.0.2 https://github.com/Brainicism/bgutil-ytdlp-pot-provider.git`, then `cd bgutil-ytdlp-pot-provider/server`, then `npm ci`, then `npx tsc`, then start it with `node build/main.js` and leave that window open. It listens on 127.0.0.1 port 4416.

- Install the plugin by downloading `bgutil-ytdlp-pot-provider.zip` from the latest release of the same repo and placing the zip in a yt-dlp plugin folder, such as a `plugins` folder next to yt-dlp.exe on Windows.

- Check it with `yt-dlp -v "<link>"` and look for a line naming the bgutil PO Token providers and a line saying a PO Token is being generated. When both lines appear, download with the normal 1080p command.

- When the token is generated and YouTube still asks to sign in, the IP block is stronger than a token can fix. A different exit IP or cookies are the only routes left.

## Try a free SOCKS5 proxy

- Use this when the IP is hard flagged and you have no account, no PO Token luck and no residential exit. Free proxy lists on GitHub publish SOCKS5 addresses that give you a different exit IP.

- Fetch the current list with `curl -sL https://cdn.jsdelivr.net/gh/proxifly/free-proxy-list@main/proxies/protocols/socks5/data.txt -o socks5.txt`. The list is refreshed every few minutes and holds thousands of addresses. Another source is ProxyScrape at `https://github.com/ProxyScrape/free-proxy-list`.

- Test one with `yt-dlp --proxy socks5://<ip>:<port> -F "<link>"`. When the format list appears, that proxy passes the check and you can download with the normal 1080p command plus the same `--proxy` flag.

- Most addresses on these lists are dead, slow or already blocked, so test a handful in a row and move on when none works. Tests on 2026-11-30 tried 54 addresses in total, 24 through yt-dlp and 30 more through curl, and none of them reached YouTube, every one ending in a reset connection or no connection at all.

- Never use a free proxy for a login or for anything with an account. The operator is a stranger. Use it only to fetch a free public video.

## Diagnose the common failures

- A format list that shows only 360p means the client is limited by SABR streaming. Switch to the TV client command above.

- A yt-dlp error that says `Sign in to confirm you're not a bot` means YouTube flagged the machine IP as a data center address. Retry the TV client command once, then try the alternatives below instead of repeating the same call.

- When client rotation fails in the same way, with android_vr and tv_downgraded both blocked while fetching the format list and no stream downloaded, the IP is hard flagged. No other client will fix it. Move on to a PO Token, a different exit IP or a free SOCKS5 proxy instead of trying more clients.

- A warning that no JavaScript runtime could be found means the extraction is incomplete and some formats will be missing. Add `--js-runtimes node` and retry.

- A download that ends with a 0 byte file counts as a failure. Delete it and try another route instead of handing it over.

## Hand the file over

- Attach the file in your reply with its own line in the form `![<filename>](sandbox://workspace/your_files/<filename>)`.

- Say the duration, the size and the resolution in plain words, and say which method produced the file.

- If the result is not the quality the user asked for, say so in the same message and name the reason in one sentence.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Websites

- [yt-dlp on GitHub](https://github.com/yt-dlp/yt-dlp) for yt-dlp releases, the extractor options and the FAQ on YouTube bot checks.

- [yt-dlp PO Token Guide](https://github.com/yt-dlp/yt-dlp/wiki/PO-Token-Guide) for the proof of origin token setup when the client routes stop working.

## Alternatives for better results

- Ask the user for browser cookies from a signed in YouTube session when every route fails. Cookies are the most reliable fix across reports, and they need a file the user exports, passed with `--cookies cookies.txt`.

- Try a PO Token provider when cookies are not an option. See the PO Token section above for the setup. It needs no account, but it does not always beat a hard IP flag.

- Try a free SOCKS5 proxy from a public list when every other route fails. See the free SOCKS5 proxy section above for the list and the test steps. Most addresses will not work, so treat it as a quick lottery and move on when none passes.

- Do not suggest Cloudflare WARP to a user in mainland China. Strict UDP blocking and WireGuard fingerprinting make it nearly unusable there. The wgcf plus wireproxy SOCKS5 route only helps outside China.

- Route the download through a residential exit IP when the data center IP stays blocked. A home connection or a mobile hotspot often works where a server IP does not.
