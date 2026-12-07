#!/usr/bin/env python3
"""Make one film through OpenRouter's video API: submit, poll, download, log the cost.

  python gen_video.py --list
      video models, newest first, with resolutions, durations, first/last-frame support (free, no key)
  python gen_video.py <out_stem> <model> <prompt_file> [--first IMG] [--last IMG] [--duration 8]
                      [--resolution 1080p] [--aspect 16:9] [--audio] [--out DIR] [--cap USD] [--dry-run]
  python gen_video.py <out_stem> <model> --resume <job_id> [--out DIR]
      poll and download a job that was already submitted (after a crash or a timeout): never pay twice

IMG is an https URL or a local file. A local file is sent as a data: URL; OpenRouter's video guide only
shows https examples, so if a provider rejects it, host the frame somewhere public and pass the URL.
Films are silent unless --audio (a scroll site plays them muted anyway, and audio can cost more).

Before submitting, the script reads the model's capabilities (free) and refuses a resolution, duration
or frame it does not support. --cap refuses to submit when the costs logged in <DIR>/calls.jsonl reach
the cap. --dry-run prints the request and exits: no key, no network, no spend.

Writes <DIR>/<out_stem>.mp4 and one JSON line per job in <DIR>/calls.jsonl (job id, status, cost).
The key is read from OPENROUTER_API_KEY and never printed. OPENROUTER_API_ORIGIN may point at a
regional origin. Stdlib only. Python 3.10+.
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
import time
import urllib.error
import urllib.request

ORIGIN = os.environ.get("OPENROUTER_API_ORIGIN", "https://openrouter.ai").rstrip("/")
API = ORIGIN + "/api/v1"
TERMINAL = {"completed", "failed", "cancelled", "expired"}


def get_json(url: str, key: str | None = None) -> dict:
    headers = {"Authorization": "Bearer " + key} if key else {}
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=120) as r:
        return json.loads(r.read().decode("utf-8"))


def models() -> list[dict]:
    try:
        d = get_json(API + "/videos/models")
    except (urllib.error.URLError, ValueError) as e:
        sys.exit(f"could not read the video model list: {e}")
    rows = d.get("data", d) if isinstance(d, dict) else d
    return sorted(rows, key=lambda m: m.get("created", 0), reverse=True)


def list_models() -> None:
    for m in models():
        day = datetime.date.fromtimestamp(m["created"]) if m.get("created") else "-"
        durs = [x for x in (m.get("supported_durations") or []) if x and x > 0]
        span = f"{min(durs)}-{max(durs)} s" if durs else "?"
        frames = "+".join(f.replace("_frame", "") for f in (m.get("supported_frame_images") or [])) or "text only"
        res = ",".join(m.get("supported_resolutions") or []) or "?"
        print(f"{day}  {m['id']:<40} {res:<22} {span:<9} frames: {frames}")


def spent(log_file: pathlib.Path) -> float:
    total = 0.0
    if log_file.exists():
        for line in log_file.read_text(encoding="utf-8").splitlines():
            try:
                total += float(json.loads(line).get("cost_usd") or 0)
            except ValueError:
                pass
    return total


def frame(src: str, kind: str) -> dict:
    if src.startswith(("http://", "https://")):
        url = src
    else:
        p = pathlib.Path(src)
        if not p.exists():
            sys.exit(f"{kind} image not found: {p}")
        mime = mimetypes.guess_type(p.name)[0] or "image/jpeg"
        url = f"data:{mime};base64,{base64.b64encode(p.read_bytes()).decode()}"
        print(f"note: {kind} sent as a data: URL; if the provider rejects it, pass a public https URL", file=sys.stderr)
    return {"type": "image_url", "image_url": {"url": url}, "frame_type": kind}


def check(model_id: str, body: dict) -> None:
    m = next((m for m in models() if m["id"] == model_id), None)
    if not m:
        sys.exit(f"{model_id} is not in the video model list; run --list")
    problems = []
    if body.get("resolution") and m.get("supported_resolutions") and body["resolution"] not in m["supported_resolutions"]:
        problems.append(f"resolution {body['resolution']} (has {m['supported_resolutions']})")
    if body.get("duration") and m.get("supported_durations") and body["duration"] not in m["supported_durations"]:
        problems.append(f"duration {body['duration']} (has {m['supported_durations']})")
    if body.get("aspect_ratio") and m.get("supported_aspect_ratios") and body["aspect_ratio"] not in m["supported_aspect_ratios"]:
        problems.append(f"aspect {body['aspect_ratio']} (has {m['supported_aspect_ratios']})")
    for f in body.get("frame_images", []):
        if f["frame_type"] not in (m.get("supported_frame_images") or []):
            problems.append(f"{f['frame_type']} (supports {m.get('supported_frame_images') or 'none'})")
    if problems:
        sys.exit(f"{model_id} does not support: " + "; ".join(problems))


def log_line(log_file: pathlib.Path, entry: dict) -> None:
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def main(argv=None) -> None:
    for stream in (sys.stdout, sys.stderr):   # a non-UTF-8 console must not crash on Arabic text
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list", action="store_true", help="list video models, newest first, and exit")
    ap.add_argument("out_stem", nargs="?")
    ap.add_argument("model", nargs="?")
    ap.add_argument("prompt_file", nargs="?", type=pathlib.Path)
    ap.add_argument("--first", help="first frame: https URL or local image")
    ap.add_argument("--last", help="last frame: https URL or local image")
    ap.add_argument("--duration", type=int, default=8, help="seconds (default 8: loops shorter than that show the seam)")
    ap.add_argument("--resolution", default="1080p")
    ap.add_argument("--aspect", default="16:9")
    ap.add_argument("--audio", action="store_true", help="ask for an audio track (off by default)")
    ap.add_argument("--out", type=pathlib.Path, default=pathlib.Path("."))
    ap.add_argument("--cap", type=float, help="spend cap in USD for everything logged in --out")
    ap.add_argument("--poll", type=int, default=30, help="seconds between status checks")
    ap.add_argument("--timeout", type=int, default=1800, help="give up polling after this many seconds")
    ap.add_argument("--resume", metavar="JOB_ID", help="poll and download an existing job instead of submitting")
    ap.add_argument("--no-check", action="store_true", help="skip the capability check")
    ap.add_argument("--dry-run", action="store_true", help="print the request and exit; no key, no spend")
    a = ap.parse_args(argv)

    if a.list:
        return list_models()
    if not (a.out_stem and a.model) or not (a.prompt_file or a.resume):
        ap.error("out_stem, model and prompt_file are required (or --resume JOB_ID, or --list)")

    body = None
    if not a.resume:
        if not a.prompt_file.exists():
            sys.exit(f"prompt file not found: {a.prompt_file}")
        body = {"model": a.model, "prompt": a.prompt_file.read_text(encoding="utf-8").strip(),
                "duration": a.duration, "resolution": a.resolution, "aspect_ratio": a.aspect,
                "generate_audio": bool(a.audio)}
        frames = [frame(src, kind) for src, kind in ((a.first, "first_frame"), (a.last, "last_frame")) if src]
        if frames:
            body["frame_images"] = frames
        if a.dry_run:
            shown = json.loads(json.dumps(body))
            for f in shown.get("frame_images", []):
                if f["image_url"]["url"].startswith("data:"):
                    f["image_url"]["url"] = f["image_url"]["url"][:40] + "...(base64 shortened)"
            print("POST", API + "/videos")
            print(json.dumps(shown, ensure_ascii=False, indent=2))
            print("dry run: nothing sent, nothing spent")
            return

    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        sys.exit("OPENROUTER_API_KEY is not set. Put it in the environment or a .env you load yourself; "
                 "this script never prints it.")
    a.out.mkdir(parents=True, exist_ok=True)
    log_file = a.out / "calls.jsonl"
    entry = {"time": datetime.datetime.now().isoformat(timespec="seconds"), "stem": a.out_stem,
             "model": a.model, "kind": "video"}

    if a.resume:
        job_id = a.resume
        poll_url = f"{API}/videos/{job_id}"
        entry["resumed"] = True
    else:
        if a.cap is not None:
            s = spent(log_file)
            if s >= a.cap:
                sys.exit(f"spend cap reached: USD {s:.2f} logged in {log_file} (cap {a.cap:.2f}). Nothing sent.")
        if not a.no_check:
            check(a.model, body)
        entry.update(prompt_file=str(a.prompt_file), duration=a.duration, resolution=a.resolution,
                     first=a.first, last=a.last)
        req = urllib.request.Request(API + "/videos", data=json.dumps(body).encode(), headers={
            "Authorization": "Bearer " + key, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                sub = json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            entry.update(status="error", error=e.read().decode("utf-8", "replace")[:400])
            log_line(log_file, entry)
            sys.exit(f"{a.out_stem} submit failed (HTTP {e.code}): {entry['error']}")
        job_id, poll_url = sub["id"], sub.get("polling_url") or f"{API}/videos/{sub['id']}"
        print(a.out_stem, "submitted, job", job_id, "(resume with --resume", job_id + ")")
    entry["job_id"] = job_id

    started, st = time.time(), {}
    while True:
        try:
            st = get_json(poll_url, key)
        except urllib.error.URLError as e:
            print("poll failed, retrying:", e, file=sys.stderr)
            st = {}
        status = st.get("status", "?")
        if status in TERMINAL:
            break
        if time.time() - started > a.timeout:
            entry["status"] = "timeout"
            log_line(log_file, entry)
            sys.exit(f"{a.out_stem} still {status} after {a.timeout} s; resume later with --resume {job_id}")
        print(a.out_stem, status, f"{int(time.time() - started)} s")
        time.sleep(a.poll)

    entry["status"] = status
    entry["cost_usd"] = (st.get("usage") or {}).get("cost")
    if status == "completed" and st.get("unsigned_urls"):
        path = a.out / f"{a.out_stem}.mp4"
        req = urllib.request.Request(st["unsigned_urls"][0], headers={"Authorization": "Bearer " + key})
        with urllib.request.urlopen(req, timeout=600) as r:
            path.write_bytes(r.read())
        entry["files"] = [str(path)]
        print(a.out_stem, "saved", path)
    else:
        entry["error"] = json.dumps(st.get("error"))[:400]
        print(a.out_stem, status.upper(), entry["error"])
    print(a.out_stem, "cost USD", entry.get("cost_usd"))
    log_line(log_file, entry)
    sys.exit(0 if status == "completed" else 1)


if __name__ == "__main__":
    main()
