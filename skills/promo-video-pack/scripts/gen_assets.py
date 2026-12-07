#!/usr/bin/env python3
"""Generate the paid assets of a promo pack from one jobs file: Seedance motion + ElevenLabs music.

Job kinds:
  i2v    animate a real product/brand image (image_url: public URL, or a local file sent as a
         data URI). role "first_frame" keeps the image's framing (ratio is forced to adaptive);
         role "reference_image" lets you pick the ratio.
  t2v    an atmospheric plate with no subject (nebula, light shafts, neon grid).
  music  an instrumental ElevenLabs track for one vibe.

Usage:
  python gen_assets.py jobs.json                        # plan + estimate (dry run)
  python gen_assets.py jobs.json --run --max-usd 15     # submit, poll, download
  python gen_assets.py jobs.json --run --max-usd 5 --only hero-1 --only hype-track
  python gen_assets.py jobs.json poll                   # resume polling (no new spend)

State is journaled next to the jobs file (<jobs>.state.json): a re-run never re-submits a job
that already has a task id, and never re-downloads a file that exists.
Env: ARK_API_KEY, ELEVENLABS_API_KEY (environment or a .env in the current folder).
"""
from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ARK = "https://ark.ap-southeast.bytepluses.com/api/v3/contents/generations/tasks"
ELEVEN = "https://api.elevenlabs.io/v1/music"


def env(key: str) -> str:
    if os.environ.get(key):
        return os.environ[key]
    p = Path(".env")
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith(key + "="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def http(url: str, headers: dict, body: dict | None = None, timeout: int = 120) -> bytes:
    r = urllib.request.Request(url, headers={**headers, "Content-Type": "application/json"})
    if body is not None:
        r.data = json.dumps(body).encode()
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:400]}") from None


def image_ref(src: str, base: Path) -> str:
    if src.startswith(("http://", "https://", "data:")):
        return src
    p = (base / src).resolve()
    if not p.exists():
        sys.exit(f"error: image not found: {p}")
    mime = mimetypes.guess_type(p.name)[0] or "image/png"
    return f"data:{mime};base64,{base64.b64encode(p.read_bytes()).decode()}"


def seedance_payload(job: dict, defaults: dict, base: Path) -> dict:
    content = [{"type": "text", "text": job["prompt"]}]
    ratio = job.get("ratio", defaults.get("ratio", "16:9"))
    if job["kind"] == "i2v":
        role = job.get("role", "reference_image")
        content.append({"type": "image_url", "image_url": {"url": image_ref(job["image_url"], base)},
                        "role": role})
        if role == "first_frame":
            ratio = "adaptive"  # required by the API for first-frame tasks
    return {"model": job.get("model", defaults.get("model", "dreamina-seedance-2-5-260628")),
            "content": content, "ratio": ratio, "duration": int(job.get("duration", 5)),
            "resolution": job.get("resolution", defaults.get("resolution", "1080p")),
            "generate_audio": False, "watermark": False}


def estimate(jobs: list[dict], pricing: dict) -> tuple[float | None, str]:
    vsec = sum(int(j.get("duration", 5)) for j in jobs if j["kind"] in ("i2v", "t2v"))
    mmin = sum(j.get("music_length_ms", 0) for j in jobs if j["kind"] == "music") / 60000
    parts = []
    if vsec:
        p = pricing.get("video_usd_per_second")
        parts.append(p * vsec if p else None)
    if mmin:
        p = pricing.get("music_usd_per_minute")
        parts.append(p * mmin if p else None)
    est = None if any(x is None for x in parts) else sum(parts)
    return est, f"{vsec}s of video + {mmin:.1f} min of music"


def log(state_file: Path, event: dict) -> None:
    p = state_file.with_name(state_file.stem.replace(".state", "") + ".ledger.jsonl")
    event = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"), **event}
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(event) + "\n")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("jobs", help="jobs JSON file (see assets/jobs.example.json)")
    ap.add_argument("mode", nargs="?", choices=("submit", "poll"), default="submit")
    ap.add_argument("--only", action="append", help="limit to these job ids (repeatable)")
    ap.add_argument("--dry-run", action="store_true", help="print the plan only (default)")
    ap.add_argument("--run", action="store_true", help="actually call the paid APIs")
    ap.add_argument("--max-usd", type=float, help="spending cap for this run")
    ap.add_argument("--confirm-unknown-cost", action="store_true",
                    help="allow --run when the jobs file has no prices")
    ap.add_argument("--interval", type=float, default=20.0)
    args = ap.parse_args()

    jobs_file = Path(args.jobs).resolve()
    spec = json.loads(jobs_file.read_text(encoding="utf-8"))
    base = jobs_file.parent
    state_file = jobs_file.with_suffix(".state.json")
    state = json.loads(state_file.read_text(encoding="utf-8")) if state_file.exists() else {}
    save = lambda: state_file.write_text(json.dumps(state, indent=2), encoding="utf-8")  # noqa: E731
    jobs = [j for j in spec["jobs"] if not args.only or j["id"] in args.only]
    todo = [j for j in jobs if not state.get(j["id"], {}).get("id")
            and not state.get(j["id"], {}).get("status") == "done" and not (base / j["out"]).exists()]

    if args.mode == "submit":
        for j in todo:
            print(f"  - {j['id']:<16} {j['kind']:<5} {j.get('duration', '')}"
                  f"{'s' if j['kind'] != 'music' else ''} -> {j['out']}")
        est, units = estimate(todo, spec.get("pricing", {}))
        print(f"[plan] {len(todo)} job(s): {units}; estimate "
              f"{'~USD %.2f' % est if est is not None else 'unknown (fill pricing in the jobs file)'}")
        if not todo:
            print("nothing to do")
            return 0
        if args.dry_run or not args.run:
            print("[plan] dry run - nothing sent. Ask the user for a cap, then --run --max-usd N.")
            return 0
        if est is None and not args.confirm_unknown_cost:
            print("[stop] price unknown: fill 'pricing' or pass --confirm-unknown-cost with an agreed cap.")
            return 0
        if est is not None and (args.max_usd is None or est > args.max_usd):
            print(f"[stop] need --max-usd at or above the estimate (USD {est:.2f}).")
            return 0

    ark = env("ARK_API_KEY")
    eleven = env("ELEVENLABS_API_KEY")
    defaults = spec.get("seedance", {})
    if args.mode == "submit":
        for j in todo:
            out = base / j["out"]
            out.parent.mkdir(parents=True, exist_ok=True)
            if j["kind"] == "music":
                if not eleven:
                    sys.exit("error: ELEVENLABS_API_KEY missing")
                body = {"prompt": j["prompt"], "music_length_ms": int(j["music_length_ms"]),
                        "model_id": j.get("model", "music_v2_5"), "force_instrumental": True}
                out.write_bytes(http(ELEVEN, {"xi-api-key": eleven}, body, timeout=300))
                state[j["id"]] = {"status": "done"}
                save()
                log(state_file, {"job": j["id"], "kind": "music", "ms": j["music_length_ms"]})
                print(f"DONE {j['id']} -> {j['out']}")
                continue
            if not ark:
                sys.exit("error: ARK_API_KEY missing")
            tid = json.loads(http(ARK, {"Authorization": f"Bearer {ark}"},
                                  seedance_payload(j, defaults, base)))["id"]
            state[j["id"]] = {"id": tid, "status": "submitted"}
            save()
            log(state_file, {"job": j["id"], "kind": j["kind"], "task": tid,
                             "seconds": int(j.get("duration", 5))})
            print(f"submitted {j['id']}: {tid}")
            time.sleep(1.0)

    pending = {j["id"]: j for j in jobs if state.get(j["id"], {}).get("status") == "submitted"}
    if pending and not ark:
        sys.exit("error: ARK_API_KEY missing")
    while pending:
        time.sleep(args.interval)
        for jid, j in list(pending.items()):
            try:
                res = json.loads(http(f"{ARK}/{state[jid]['id']}", {"Authorization": f"Bearer {ark}"}))
            except Exception as e:
                print(f"{jid}: poll error {e} (retrying)")
                continue
            st = res.get("status")
            if st == "succeeded":
                urllib.request.urlretrieve(res["content"]["video_url"], base / j["out"])
                state[jid]["status"] = "done"
                save()
                print(f"DONE {jid} -> {j['out']}")
                pending.pop(jid)
            elif st in ("failed", "expired", "cancelled"):
                state[jid].update({"status": st, "detail": json.dumps(res)[:300]})
                save()
                print(f"FAILED {jid}: {json.dumps(res)[:200]}")
                pending.pop(jid)
            else:
                print(f"{jid}: {st}")
    print("all jobs settled. Spot-check every clip and track before compositing.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
