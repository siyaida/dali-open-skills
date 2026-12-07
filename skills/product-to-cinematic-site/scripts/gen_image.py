#!/usr/bin/env python3
"""Generate one image through an OpenRouter image model (logo drafts, atmosphere stills).

  python gen_image.py --list
      image-output models, newest first (free, no key). Pick from this list, not from memory.
  python gen_image.py <out_stem> <model> <prompt_file> [reference_image ...] [--out DIR] [--aspect 16:9]
                      [--cap USD] [--dry-run]

Saves <DIR>/<out_stem>.<ext>, appends one JSON line to <DIR>/calls.jsonl (model, prompt file, status,
cost) and prints the cost OpenRouter reports for the call.

--cap USD    refuse to call when the costs already logged in <DIR>/calls.jsonl reach USD (a spend cap
             that survives restarts; give each asset family its own DIR or the same cap).
--dry-run    print the request that would be sent (images shortened) and exit; no key needed, no spend.

The key is read from the OPENROUTER_API_KEY environment variable and never printed or logged.
Stdlib only. Python 3.10+.
"""
from __future__ import annotations

import argparse
import base64
import datetime
import json
import mimetypes
import os
import pathlib
import sys
import urllib.error
import urllib.request

ORIGIN = os.environ.get("OPENROUTER_API_ORIGIN", "https://openrouter.ai").rstrip("/")
API = ORIGIN + "/api/v1"


def list_models() -> None:
    try:
        data = json.loads(urllib.request.urlopen(API + "/models", timeout=60).read().decode("utf-8"))["data"]
    except (urllib.error.URLError, KeyError, ValueError) as e:
        sys.exit(f"could not read the model list: {e}")
    rows = [m for m in data
            if "image" in (m.get("architecture", {}).get("output_modalities") or [])
            and not m["id"].startswith("openrouter/")]          # routers are not image models
    rows.sort(key=lambda m: m.get("created", 0), reverse=True)
    for m in rows:
        day = datetime.date.fromtimestamp(m.get("created", 0))
        ins = ",".join(m.get("architecture", {}).get("input_modalities", []))
        print(f"{day}  {m['id']:<44} {m.get('name', '')}  (in: {ins})")


def spent(log_file: pathlib.Path) -> float:
    total = 0.0
    if log_file.exists():
        for line in log_file.read_text(encoding="utf-8").splitlines():
            try:
                total += float(json.loads(line).get("cost_usd") or 0)
            except ValueError:
                pass
    return total


def data_url(path: str) -> str:
    p = pathlib.Path(path)
    if not p.exists():
        sys.exit(f"reference image not found: {p}")
    mime = mimetypes.guess_type(p.name)[0] or "image/png"
    return f"data:{mime};base64,{base64.b64encode(p.read_bytes()).decode()}"


def main(argv=None) -> None:
    for stream in (sys.stdout, sys.stderr):   # a non-UTF-8 console must not crash on Arabic text
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list", action="store_true", help="list image-output models, newest first, and exit")
    ap.add_argument("out_stem", nargs="?")
    ap.add_argument("model", nargs="?", help="an id from --list, e.g. provider/model-name")
    ap.add_argument("prompt_file", nargs="?", type=pathlib.Path)
    ap.add_argument("refs", nargs="*", help="reference images (the mark, a first frame) sent with the prompt")
    ap.add_argument("--out", type=pathlib.Path, default=pathlib.Path("."))
    ap.add_argument("--aspect", help="e.g. 16:9, 1:1, 9:16 (also say the ratio in the prompt)")
    ap.add_argument("--cap", type=float, help="spend cap in USD for everything logged in --out")
    ap.add_argument("--dry-run", action="store_true", help="print the request and exit; no key, no spend")
    a = ap.parse_args(argv)

    if a.list:
        return list_models()
    if not (a.out_stem and a.model and a.prompt_file):
        ap.error("out_stem, model and prompt_file are required (or use --list)")
    if not a.prompt_file.exists():
        sys.exit(f"prompt file not found: {a.prompt_file}")
    prompt = a.prompt_file.read_text(encoding="utf-8").strip()
    content = [{"type": "text", "text": prompt}]
    for r in a.refs:
        content.append({"type": "image_url", "image_url": {"url": data_url(r)}})
    body = {"model": a.model, "modalities": ["image", "text"], "messages": [{"role": "user", "content": content}]}
    if a.aspect:
        body["image_config"] = {"aspect_ratio": a.aspect}

    if a.dry_run:
        shown = json.loads(json.dumps(body))
        for part in shown["messages"][0]["content"]:
            if part["type"] == "image_url":
                part["image_url"]["url"] = part["image_url"]["url"][:40] + "...(base64 shortened)"
        print("POST", API + "/chat/completions")
        print(json.dumps(shown, ensure_ascii=False, indent=2))
        print("dry run: nothing sent, nothing spent")
        return

    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        sys.exit("OPENROUTER_API_KEY is not set. Put it in the environment or a .env you load yourself; "
                 "this script never prints it.")
    a.out.mkdir(parents=True, exist_ok=True)
    log_file = a.out / "calls.jsonl"
    if a.cap is not None:
        s = spent(log_file)
        if s >= a.cap:
            sys.exit(f"spend cap reached: USD {s:.2f} logged in {log_file} (cap {a.cap:.2f}). Nothing sent.")

    req = urllib.request.Request(API + "/chat/completions", data=json.dumps(body).encode(), headers={
        "Authorization": "Bearer " + key, "Content-Type": "application/json"})
    log = {"time": datetime.datetime.now().isoformat(timespec="seconds"), "stem": a.out_stem, "model": a.model,
           "prompt_file": str(a.prompt_file), "refs": [str(r) for r in a.refs]}
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            data = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        data = {"error": {"http": e.code, "body": e.read().decode("utf-8", "replace")[:400]}}
    except urllib.error.URLError as e:
        data = {"error": {"network": str(e.reason)}}

    if "error" in data:
        log["status"] = "error"
        log["error"] = json.dumps(data["error"])[:400]
        print(a.out_stem, "ERROR", log["error"])
    else:
        msg = data["choices"][0]["message"]
        images = msg.get("images") or []
        log["status"] = "ok" if images else "no_image"
        log["cost_usd"] = (data.get("usage") or {}).get("cost")
        for i, im in enumerate(images):
            head, b64 = im["image_url"]["url"].split(",", 1)
            ext = "png" if "png" in head else "webp" if "webp" in head else "jpg"
            path = a.out / (f"{a.out_stem}.{ext}" if i == 0 else f"{a.out_stem}-{i}.{ext}")
            path.write_bytes(base64.b64decode(b64))
            log.setdefault("files", []).append(str(path))
            print(a.out_stem, "saved", path)
        if not images:
            print(a.out_stem, "NO IMAGE", (msg.get("content") or "")[:300])
        print(a.out_stem, "cost USD", log.get("cost_usd"))
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(json.dumps(log, ensure_ascii=False) + "\n")
    sys.exit(0 if log["status"] == "ok" else 1)


if __name__ == "__main__":
    main()
