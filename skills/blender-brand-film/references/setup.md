# Setup (Windows, macOS, Linux)

Run `python ${CLAUDE_SKILL_DIR}/scripts/preflight.py` (or `scripts/preflight.py` inside a project)
first; it checks everything below and never prints a key.

## Local tools

| Need | Windows | macOS | Linux |
| --- | --- | --- | --- |
| Blender 5.3 (or 5.2 LTS) | `winget install --id BlenderFoundation.Blender --exact` | `brew install --cask blender` | `sudo snap install blender --classic`, or Flathub `org.blender.Blender`, or the tarball from download.blender.org |
| FFmpeg | `winget install Gyan.FFmpeg` | `brew install ffmpeg` | distro package (Ubuntu 24.04 ships 6.1; it works, 7 or newer is better) |
| Python 3.10+ | python.org or `winget install Python.Python.3.13` | `brew install python` | distro package |
| Python packages | `pip install playwright Pillow` then `playwright install chromium` | same | same |
| Optional, PNG logos only | `pip install opencv-python numpy` | same | same |

Blender is found through the `BLENDER` environment variable, then `PATH`, then the usual install
folders (`scripts/toolpaths.py`). On Windows the installer does not add Blender to `PATH`; either set
`BLENDER` to the full path of `blender.exe` or let `toolpaths.py` find it under Program Files.

Versions at the time of writing (Dec 2026): Blender 5.3.0 is the current release and 5.2.5 the LTS
(download.blender.org/release), bundling Python 3.13. The engine scripts were written against the 5.3
Python API and avoid the APIs removed in 5.0. Check your version with `blender --version`.

Eevee needs an OpenGL-capable GPU. On a headless Linux server use Cycles for the preview
(`preview.py --engine cycles`).

## Keys (only for the paid steps)

| Key | Used by | Where it comes from |
| --- | --- | --- |
| `ELEVENLABS_API_KEY` | `05_audio_generate.py` | elevenlabs.io, profile, API keys |
| `RUNPOD_API_KEY` | `runpodctl` via `farm/farm.py` | console.runpod.io, settings, API keys (or `runpodctl` login) |

Put them in your shell environment or in the project's `.env` (the scaffold's `.gitignore` already
excludes it). The scripts read `.env` without overriding variables that are already set, and never
print a value. Do not paste a key into chat, a script or a commit.

## Render farm tools (only for `farm.py`)

| Need | Check | Install |
| --- | --- | --- |
| runpodctl 3.x | `runpodctl version` | the binary for your OS from github.com/runpod/runpodctl/releases, on `PATH` |
| OpenSSH client (`ssh`, `scp`) | `ssh -V` | built into Windows 10+, macOS and most Linux distributions |
| An SSH key on the Runpod account | `runpodctl ssh list-keys` | `ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519 -N ""` then `runpodctl ssh add-key --key-file ~/.ssh/id_ed25519.pub` |

The key must be on the account before a pod boots; Runpod injects keys at start-up. A key at another
path is fine: pass `--key` to `farm.py` or set `RUNPOD_SSH_KEY`.

## Brand inputs

- **Logo**: an SVG is best. Give each piece an `id`, and optionally `data-group` (which pieces share
  a material, for example `accent`, `warm`, `ink`) and `data-finish` (`lacquer`, `metal`, `satin`).
  The sample `assets/logo_src/lumora-mark.svg` shows the convention. A PNG works too; the tracer
  splits it by colour and reports how well the trace matches (IoU).
- **Fonts**: optional. Put the TTFs named in `film.BRAND` (`font_regular`, `font_bold`) in
  `assets/fonts/`. Without them Blender uses its built-in font and the HTML pages use a system font.
  Only commit fonts whose licence allows it (SIL OFL or Apache), with the licence file. The examples
  name Inter (OFL), which you download from its official release page yourself.
- **A photo of a person**: only if a real person appears, and only with that person's permission.

## Disk

About 3-10 GB locally (screen or page frames, mezzanines, end card, deliverables). The 16-bit 4K
frames stay on the pods and travel as a mezzanine. Rendering 4K locally needs about 25 MB per frame.
