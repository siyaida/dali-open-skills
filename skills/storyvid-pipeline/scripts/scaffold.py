#!/usr/bin/env python3
"""Scaffold a StoryVid project into a folder.

Usage:
  python scaffold.py <folder> [--name ProjectName] [--force-scripts]

Creates the directory tree, copies the pipeline scripts into <folder>/assets-gen/ (the project
owns its copy), and writes a starter shots.py, .env, .gitignore and README. Safe to re-run:
it never overwrites an existing shots.py or .env, and only refreshes scripts with
--force-scripts.
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
SCRIPTS = SKILL / "scripts"
ASSETS = SKILL / "assets"

PIPELINE_FILES = ["storyvid_lib.py", "pilot.py", "t2v_pipeline.py", "gen_audio.py",
                  "app_demo.py", "assemble.py", "notify_webhook.py"]

DIRS = ["assets-gen", "public/clips", "public/clips2", "public/audio", "public/brand",
        "public/fonts", "out"]

ENV_TEMPLATE = """# Keys stay here (gitignored). Scripts read the environment first, then this file.
# Seedance on BytePlus ModelArk - text-to-video
ARK_API_KEY=
# ElevenLabs - music + voice-over
ELEVENLABS_API_KEY=
# Optional delivery webhook (Slack, Discord, Teams, or your own endpoint)
DELIVERY_WEBHOOK_URL=
"""

GITIGNORE = """.env
out/
public/clips/
public/clips2/
public/audio/
assets-gen/*.json
__pycache__/
"""

README = """# {name} - StoryVid project

Run in order from this folder. Paid steps are dry runs until you add `--run --max-usd N`.

1. **Pilot (free, ffmpeg only):** `python assets-gen/pilot.py demo`
   Watch `out/pilot-demo-en.mp4` and `out/pilot-demo-ar.mp4`. Edit `shots.py` and re-run until
   timing, captions and story feel right. Generate nothing until the pilot is approved.
2. **Visuals:** `python assets-gen/t2v_pipeline.py` (plan) then `--run --max-usd 10`
   Optional app-UI beat (free): `python assets-gen/app_demo.py`
3. **Audio:** `python assets-gen/gen_audio.py` (plan) then `--run --max-usd 2`
4. **Assemble (free):** `python assets-gen/assemble.py demo`  -> `out/{name}-Demo-EN.mp4`
5. **Deliver (optional):** `python assets-gen/notify_webhook.py` (preview) then `--send`

All creative and brand data lives in `shots.py`. Fill `.env`, put `public/brand/logo.png`
(and `public/brand/app-ui.png` for an app demo) in place before generating.
Spend is logged to `out/spend-ledger.jsonl`.
"""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", help="target project folder (created if missing)")
    ap.add_argument("--name", help="project name used in output filenames (default: folder name)")
    ap.add_argument("--force-scripts", action="store_true",
                    help="overwrite assets-gen/*.py with the skill's current scripts")
    args = ap.parse_args()

    root = Path(args.folder).expanduser().resolve()
    name = args.name or root.name
    if not name.replace("-", "").replace("_", "").isalnum():
        sys.exit("error: project name must be letters, digits, - or _ (it is used in filenames)")
    root.mkdir(parents=True, exist_ok=True)
    for d in DIRS:
        (root / d).mkdir(parents=True, exist_ok=True)

    ag = root / "assets-gen"
    for f in PIPELINE_FILES:
        dst = ag / f
        if dst.exists() and not args.force_scripts:
            continue
        shutil.copy2(SCRIPTS / f, dst)

    shots = root / "shots.py"
    if shots.exists():
        print("shots.py exists - left untouched")
    else:
        tpl = (ASSETS / "shots.template.py").read_text(encoding="utf-8")
        shots.write_text(tpl.replace("__PROJECT__", name), encoding="utf-8")

    for fname, body in ((".env", ENV_TEMPLATE), (".gitignore", GITIGNORE)):
        p = root / fname
        if not p.exists():
            p.write_text(body, encoding="utf-8")
    (root / "README.md").write_text(README.format(name=name), encoding="utf-8")

    print(f"scaffolded StoryVid project '{name}' at {root}")
    print("next: edit shots.py, then run the free pilot:")
    print(f'  cd "{root}"')
    print("  python assets-gen/pilot.py demo")
    return 0


if __name__ == "__main__":
    sys.exit(main())
