#!/usr/bin/env python3
"""STEP 5 (optional) - announce finished films on a webhook. Outward-facing: preview first.

Posts a short message listing the films in out/ to DELIVERY_WEBHOOK_URL. It sends a text
message only - webhooks cannot upload files. Upload the MP4s yourself (drive, chat app,
or a bot token with file-upload rights) and paste the link with --link.

Usage:
  python assets-gen/notify_webhook.py                     # print the payload (no send)
  python assets-gen/notify_webhook.py --send --link https://files.example/drape-demo
  python assets-gen/notify_webhook.py --send --format discord

Formats: slack ({"text": ...}), discord ({"content": ...}), json (full manifest).
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from storyvid_lib import env, load_shots, project_root, utf8_stdout  # noqa: E402


def main() -> int:
    utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--send", action="store_true", help="actually POST (default: preview only)")
    ap.add_argument("--format", choices=("slack", "discord", "json"), default="slack")
    ap.add_argument("--link", help="where the files can be downloaded (you upload them)")
    args = ap.parse_args()

    sh = load_shots()
    out = project_root() / "out"
    films = sorted(out.glob(f"{sh.CONFIG['project']}-*.mp4"))
    lines = [f"- {f.name} ({f.stat().st_size / 1048576:.1f} MB)" for f in films]
    text = (f"{sh.CONFIG['project']}: {len(films)} film(s) ready\n" + ("\n".join(lines) or "(none found)")
            + (f"\nDownload: {args.link}" if args.link else "\n(files are local; no link given)"))
    if args.format == "slack":
        payload = {"text": text}
    elif args.format == "discord":
        payload = {"content": text[:1900]}
    else:
        payload = {"project": sh.CONFIG["project"], "link": args.link,
                   "films": [{"name": f.name, "bytes": f.stat().st_size} for f in films]}
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    if not args.send:
        print("\npreview only - add --send to post it (confirm with the user first).")
        return 0
    url = env("DELIVERY_WEBHOOK_URL")
    if not url:
        sys.exit("error: DELIVERY_WEBHOOK_URL is not set (environment or .env)")
    r = urllib.request.Request(url, data=json.dumps(payload).encode(),
                               headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=30) as resp:
        print(f"sent: HTTP {resp.status}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
