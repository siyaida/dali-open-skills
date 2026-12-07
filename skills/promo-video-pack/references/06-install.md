# 06 - Install on Windows, macOS or Linux (verified 2026-12-07)

Run `python ${CLAUDE_SKILL_DIR}/scripts/preflight.py` first; it prints only what is missing,
with the command for the current OS.

| Tool | Windows (winget, no admin) | macOS (Homebrew) | Debian/Ubuntu |
|---|---|---|---|
| Node.js LTS | `winget install --id OpenJS.NodeJS.LTS -e` | `brew install node` | distro `nodejs` or nodejs.org LTS |
| git | `winget install --id Git.Git -e` | `xcode-select --install` | `sudo apt install git` |
| ffmpeg + ffprobe | `winget install --id Gyan.FFmpeg -e` | `brew install ffmpeg` | `sudo apt install ffmpeg` |
| yt-dlp | `winget install --id yt-dlp.yt-dlp -e` | `brew install yt-dlp` | `python3 -m pip install -U "yt-dlp[default]"` |
| deno (JS runtime for yt-dlp) | `winget install --id DenoLand.Deno -e` | installed with yt-dlp | `curl -fsSL https://deno.land/install.sh \| sh` |
| Python 3.10+ | `winget install --id Python.Python.3.13 -e` | `brew install python` | distro `python3` |

Notes:

- winget package ids above were checked with `winget show` on 2026-12-07; Homebrew formulae
  with formulae.brew.sh the same day.
- Remotion downloads its own rendering binaries on first render; the system ffmpeg is used
  only for reference analysis and quick clip fixes. This pack does not burn subtitles with
  ffmpeg, so libass is not required here.
- Open a new terminal after winget installs so PATH picks up the new tools.
- Update yt-dlp often (`yt-dlp -U`, `brew upgrade yt-dlp`, or re-run the pip command):
  YouTube changes break older versions.

## Keys (only for the paid steps)

Create `<workspace>/.env` (it is gitignored):

```
ARK_API_KEY=          # BytePlus ModelArk (Seedance); enable the model in the console
ELEVENLABS_API_KEY=   # ElevenLabs (music)
```

## Private repositories

Prefer the official CLIs, which keep tokens out of the remote URL:
`gh repo clone owner/name` (GitHub) or `glab repo clone group/name` (GitLab). If you must use
a token, read it from an environment variable, clone, then remove it from the remote:
`git remote set-url origin https://<host>/<group>/<project>.git`. Ask for read-only scope
(`read_repository` on GitLab, a fine-grained read-only token on GitHub).
