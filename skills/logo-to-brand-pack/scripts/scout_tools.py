#!/usr/bin/env python3
"""Scout the machine before a brand-pack run: tools, Python libraries, GPU, disk, and which provider
keys are set (names only; values are never printed).

Paste the output into the brief's "Tool rules" section so every agent knows what it can use.

    python scout_tools.py
    python scout_tools.py --root "/path/to/project" --json

Standard library only. Read-only: it runs version commands and nothing else.
"""
from __future__ import annotations

import argparse
import glob
import importlib.util
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

PY_MODULES = {
    "playwright": "profile PDFs, site screenshots, title rendering (then: python -m playwright install chromium)",
    "PIL": "image processing (pip install Pillow)",
    "numpy": "image maths",
    "cv2": "logo matte and registration (pip install opencv-python)",
    "fontTools": "font subsetting and checks",
    "fitz": "PDF pages to pictures for the hub reader (pip install PyMuPDF)",
    "jinja2": "profile templates",
    "shapely": "SVG geometry prep for Blender (system Python)",
}
KEYS = {
    "FAL_KEY": "fal.ai", "REPLICATE_API_TOKEN": "Replicate", "ELEVENLABS_API_KEY": "ElevenLabs (voice, transcription, sound effects)",
    "GEMINI_API_KEY": "Google Gemini API (image, TTS, music)", "GOOGLE_API_KEY": "Google Gemini API (alternative name)",
    "OPENAI_API_KEY": "OpenAI (image, TTS, transcription)", "RUNPOD_API_KEY": "Runpod cloud GPUs",
    "NETLIFY_AUTH_TOKEN": "Netlify (WARNING: an old value here overrides `netlify login`; unset it if the CLI says the session expired)",
}


def run(cmd: list[str], timeout: int = 30) -> str:
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return (out.stdout or out.stderr).strip().splitlines()[0] if (out.stdout or out.stderr).strip() else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def find_blender() -> str | None:
    if os.environ.get("BLENDER") and Path(os.environ["BLENDER"]).exists():
        return os.environ["BLENDER"]
    found = shutil.which("blender")
    if found:
        return found
    candidates = sorted(glob.glob("C:/Program Files/Blender Foundation/Blender */blender.exe"), reverse=True)
    candidates += ["/Applications/Blender.app/Contents/MacOS/Blender", "/usr/bin/blender", "/snap/bin/blender"]
    return next((c for c in candidates if Path(c).exists()), None)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=Path.cwd(), help="project root, for the free-disk check")
    ap.add_argument("--json", action="store_true")
    ns = ap.parse_args()

    report: dict = {"os": f"{platform.system()} {platform.release()}", "python": sys.version.split()[0]}
    blender = find_blender()
    report["blender"] = {"path": blender, "version": run([blender, "--version"], 60) if blender else None}
    for tool in ("ffmpeg", "ffprobe", "node", "netlify", "runpodctl", "treg", "uv"):
        path = shutil.which(tool)
        flag = "-version" if tool.startswith("ff") else "--version"
        report[tool] = {"path": path, "version": run([path, flag]) if path else None}
    chrome = [p for p in ("C:/Program Files/Google/Chrome/Application/chrome.exe",
                          "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") if Path(p).exists()]
    report["google_chrome"] = chrome[0] if chrome else shutil.which("google-chrome") or shutil.which("google-chrome-stable")
    report["python_modules"] = {m: bool(importlib.util.find_spec(m)) for m in PY_MODULES}
    smi = shutil.which("nvidia-smi")
    report["gpu"] = run([smi, "--query-gpu=name,memory.total", "--format=csv,noheader"]) if smi else (
        "Apple Silicon (Metal)" if platform.system() == "Darwin" and platform.machine() == "arm64" else "none detected")
    try:
        free = shutil.disk_usage(ns.root if ns.root.exists() else Path.home()).free / 1e9
        report["disk_free_gb"] = round(free, 1)
    except OSError:
        report["disk_free_gb"] = None
    report["keys_set"] = {k: bool(os.environ.get(k)) for k in KEYS}

    if ns.json:
        print(json.dumps(report, indent=2))
        return 0
    print("## Tools found (scout)")
    print(f"- OS {report['os']}, Python {report['python']}")
    b = report["blender"]
    print(f"- Blender: {b['version'] or 'NOT FOUND'}" + (f" at `{b['path']}`" if b["path"] else " (set BLENDER=/path/to/blender)"))
    print(f"- GPU: {report['gpu']}")
    for tool in ("ffmpeg", "node", "netlify", "runpodctl", "treg", "uv"):
        t = report[tool]
        print(f"- {tool}: {t['version'] or 'not found'}")
    print(f"- Google Chrome (MP4 playback tests): {report['google_chrome'] or 'not found'}")
    missing = [m for m, ok in report["python_modules"].items() if not ok]
    print("- Python modules: " + ", ".join(m for m, ok in report["python_modules"].items() if ok)
          + (f"; MISSING: {', '.join(missing)}" if missing else ""))
    for m in missing:
        print(f"    {m}: {PY_MODULES[m]}")
    if report["disk_free_gb"] is not None:
        warn = "  (a three-language pack took about 3 GB; frames are the bulk)" if report["disk_free_gb"] < 15 else ""
        print(f"- Free disk: {report['disk_free_gb']} GB{warn}")
    print("- Provider keys set (values not shown): "
          + (", ".join(f"{k} ({KEYS[k]})" for k, ok in report["keys_set"].items() if ok) or "none"))
    print("- treg MCP tools cannot be detected from a script: check for mcp__treg__* tools in the session.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
