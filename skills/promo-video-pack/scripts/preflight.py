#!/usr/bin/env python3
"""Preflight for a promo video pack: checks tools and keys, prints install commands for THIS OS.

Usage:
  python preflight.py [--workspace DIR]

Checks: Node.js + npx, Python, git, ffmpeg + ffprobe, yt-dlp, a JavaScript runtime for
yt-dlp (deno recommended), and whether ARK_API_KEY / ELEVENLABS_API_KEY are set (values are
never printed). Exit code 0 when the free steps can run, 1 otherwise.
"""
from __future__ import annotations

import argparse
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

INSTALL = {
    "Windows": {
        "node": "winget install --id OpenJS.NodeJS.LTS -e",
        "git": "winget install --id Git.Git -e",
        "ffmpeg": "winget install --id Gyan.FFmpeg -e",
        "yt-dlp": "winget install --id yt-dlp.yt-dlp -e   (or: python -m pip install -U \"yt-dlp[default]\")",
        "deno": "winget install --id DenoLand.Deno -e",
    },
    "Darwin": {
        "node": "brew install node",
        "git": "xcode-select --install   (or: brew install git)",
        "ffmpeg": "brew install ffmpeg",
        "yt-dlp": "brew install yt-dlp   (pulls in deno)",
        "deno": "brew install deno",
    },
    "Linux": {
        "node": "use your distro's nodejs package or https://nodejs.org (LTS)",
        "git": "sudo apt install git",
        "ffmpeg": "sudo apt install ffmpeg",
        "yt-dlp": "python3 -m pip install -U \"yt-dlp[default]\"   (or pipx install yt-dlp)",
        "deno": "curl -fsSL https://deno.land/install.sh | sh",
    },
}


def version(cmd: list[str]) -> str | None:
    exe = shutil.which(cmd[0])
    if not exe:
        return None
    try:
        out = subprocess.run([exe, *cmd[1:]], capture_output=True, text=True, timeout=20,
                             encoding="utf-8", errors="replace")
        return (out.stdout or out.stderr).strip().splitlines()[0][:80]
    except Exception:
        return "found (version unknown)"


def ytdlp_version() -> str | None:
    v = version(["yt-dlp", "--version"])
    if v:
        return v
    try:
        out = subprocess.run([sys.executable, "-m", "yt_dlp", "--version"], capture_output=True,
                             text=True, timeout=20)
        return f"{out.stdout.strip()} (python -m yt_dlp)" if out.returncode == 0 else None
    except Exception:
        return None


def env_has(key: str, workspace: Path) -> bool:
    if os.environ.get(key):
        return True
    envf = workspace / ".env"
    if envf.exists():
        for line in envf.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith(key + "=") and line.split("=", 1)[1].strip():
                return True
    return False


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workspace", default=".", help="folder whose .env to check (default: cwd)")
    args = ap.parse_args()
    ws = Path(args.workspace).resolve()
    osname = platform.system() if platform.system() in INSTALL else "Linux"
    hints = INSTALL[osname]

    checks = [
        ("node", version(["node", "--version"]), True),
        ("npx", version(["npx", "--version"]), True),
        ("python", f"{platform.python_version()}", True),
        ("git", version(["git", "--version"]), True),
        ("ffmpeg", version(["ffmpeg", "-version"]), True),
        ("ffprobe", version(["ffprobe", "-version"]), True),
        ("yt-dlp", ytdlp_version(), True),
        ("deno", version(["deno", "--version"]), False),
    ]
    ok = True
    print(f"OS: {osname} {platform.release()}   workspace: {ws}\n")
    for name, ver, required in checks:
        if ver:
            print(f"  ok       {name:<8} {ver}")
        else:
            tag = "MISSING " if required else "optional"
            hint = hints.get(name if name != "ffprobe" else "ffmpeg") or hints.get(name.replace("npx", "node"), "")
            print(f"  {tag} {name:<8} install: {hint}")
            ok &= not required
    if not version(["deno", "--version"]):
        print("\n  note: YouTube downloads need yt-dlp-ejs plus a JavaScript runtime; yt-dlp enables "
              "deno by default. Without one, YouTube may fail or offer fewer formats.")
    print()
    for key, use in (("ARK_API_KEY", "Seedance motion (paid, optional)"),
                     ("ELEVENLABS_API_KEY", "ElevenLabs music (paid, optional)")):
        print(f"  {'set    ' if env_has(key, ws) else 'not set'}  {key:<20} {use}")
    print("\nKeys belong in the workspace .env (gitignored) or the environment. Never paste them in chat.")
    print("Remotion licence: free for individuals and organisations of up to 3 people; larger "
          "companies need a Company Licence (see references/01-scaffold.md).")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
