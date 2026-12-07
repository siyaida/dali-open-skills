#!/usr/bin/env python3
"""STEP 2 - text-to-video on BytePlus ModelArk (Seedance). Paid.

Submit all shots, then poll, then download to public/clips/. Checkpointed in
assets-gen/t2v-tasks.json: a re-run resumes polling and never re-submits (never re-bills) a
shot that already has a task id. People come from text only - no person reference images.

Usage:
  python assets-gen/t2v_pipeline.py                      # plan + cost estimate (dry run)
  python assets-gen/t2v_pipeline.py --run --max-usd 10   # submit, poll, download
  python assets-gen/t2v_pipeline.py poll                 # resume polling only (no new spend)
  python assets-gen/t2v_pipeline.py --run --max-usd 3 --only hook --only land
  python assets-gen/t2v_pipeline.py --reset reveal       # forget a shot's task so it can be redone

Env: ARK_API_KEY (environment or .env). Model and resolution come from CONFIG.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from storyvid_lib import (add_spend_args, env, ledger, load_shots, project_root,  # noqa: E402
                          spend_gate, utf8_stdout)

API = "https://ark.ap-southeast.bytepluses.com/api/v3/contents/generations/tasks"
TERMINAL_FAIL = ("failed", "cancelled", "expired")


def req(url: str, key: str, data: dict | None = None) -> dict:
    r = urllib.request.Request(url, headers={"Authorization": f"Bearer {key}",
                                             "Content-Type": "application/json"})
    if data is not None:
        r.data = json.dumps(data).encode()
    try:
        with urllib.request.urlopen(r, timeout=90) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:400]
        raise RuntimeError(f"HTTP {e.code}: {body}") from None


def state_path() -> Path:
    return project_root() / "assets-gen" / "t2v-tasks.json"


def load_state() -> dict:
    p = state_path()
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def save_state(s: dict) -> None:
    state_path().write_text(json.dumps(s, indent=2), encoding="utf-8")


def submit_all(sh, shots, state: dict, key: str, price) -> None:
    cfg = sh.CONFIG
    ratio = "9:16" if cfg["H"] > cfg["W"] else ("1:1" if cfg["H"] == cfg["W"] else "16:9")
    for name, dur, prompt in shots:
        if state.get(name, {}).get("id"):
            continue
        payload = {"model": cfg.get("t2v_model", "dreamina-seedance-2-5-260628"),
                   "content": [{"type": "text", "text": prompt}],
                   "ratio": ratio, "duration": int(dur),
                   "resolution": cfg.get("t2v_resolution", "720p"),
                   "generate_audio": False,   # default is true on 2.x - music/VO come later
                   "watermark": False}
        tid = None
        for attempt in range(4):
            try:
                tid = req(API, key, payload)["id"]
                break
            except Exception as e:  # transient network or 5xx
                print(f"submit {name} retry {attempt + 1}/4: {e}", flush=True)
                if "HTTP 4" in str(e) and "429" not in str(e):
                    break  # a 4xx other than rate-limit will not fix itself
                time.sleep(8 * (attempt + 1))
        if not tid:
            print(f"submit {name} FAILED - fix the prompt or settings, then re-run", flush=True)
            continue
        state[name] = {"id": tid, "status": "submitted"}
        save_state(state)
        est = price * dur if price else None
        ledger({"step": "t2v", "shot": name, "task": tid, "seconds": dur, "est_usd": est})
        print(f"submitted {name}: {tid}", flush=True)
        time.sleep(1.5)


def poll(shots, state: dict, key: str, interval: float = 20.0) -> int:
    clips = project_root() / "public" / "clips"
    clips.mkdir(parents=True, exist_ok=True)
    names = {n for n, _d, _p in shots}
    pending = {n for n in names if state.get(n, {}).get("id")
               and state[n].get("status") not in ("done",) + TERMINAL_FAIL}
    while pending:
        time.sleep(interval)
        for name in sorted(pending):
            tid = state[name]["id"]
            try:
                res = req(f"{API}/{tid}", key)
            except Exception as e:
                print(f"{name}: poll error {e} (will retry)", flush=True)
                continue
            st = res.get("status")
            if st == "succeeded":
                url = res["content"]["video_url"]  # signed URL, expires - download now
                urllib.request.urlretrieve(url, clips / f"{name}.mp4")
                state[name] = {"id": tid, "status": "done"}
                save_state(state)
                print(f"DONE {name} -> public/clips/{name}.mp4", flush=True)
                pending.discard(name)
            elif st in TERMINAL_FAIL:
                state[name] = {"id": tid, "status": st, "detail": json.dumps(res)[:300]}
                save_state(state)
                print(f"FAILED {name}: {json.dumps(res)[:200]}", flush=True)
                pending.discard(name)
            else:
                print(f"{name}: {st}", flush=True)
    done = sum(1 for n in names if state.get(n, {}).get("status") == "done")
    print(f"\n{done}/{len(names)} clips in public/clips/. Extract a frame from each and LOOK "
          "before assembling.", flush=True)
    return 0 if done == len(names) else 2


def main() -> int:
    utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", nargs="?", choices=("submit", "poll"), default="submit")
    ap.add_argument("--only", action="append", help="limit to these shot names (repeatable)")
    ap.add_argument("--reset", action="append", default=[], help="forget a shot's task id")
    ap.add_argument("--interval", type=float, default=20.0, help="poll interval in seconds")
    add_spend_args(ap)
    args = ap.parse_args()

    sh = load_shots()
    shots = [s for s in sh.T2V_SHOTS if not args.only or s[0] in args.only]
    state = load_state()
    for name in args.reset:
        state.pop(name, None)
        print(f"reset {name}")
    if args.reset:
        save_state(state)

    todo = [s for s in shots if not state.get(s[0], {}).get("id")]
    seconds = sum(int(d) for _n, d, _p in todo)
    price = (sh.CONFIG.get("pricing") or {}).get("video_usd_per_second")
    est = price * seconds if price else None
    model = sh.CONFIG.get("t2v_model")

    if args.mode == "poll":
        key = env("ARK_API_KEY")
        if not key:
            sys.exit("error: ARK_API_KEY missing (environment or .env)")
        return poll(shots, state, key, args.interval)

    for n, d, _p in todo:
        print(f"  - {n}: {d}s")
    if not spend_gate(f"{len(todo)} new clip(s) on {model} @ {sh.CONFIG.get('t2v_resolution')}",
                      est, f"{seconds}s of video", args):
        return 0
    key = env("ARK_API_KEY")
    if not key:
        sys.exit("error: ARK_API_KEY missing (environment or .env)")
    submit_all(sh, shots, state, key, price)
    return poll(shots, state, key, args.interval)


if __name__ == "__main__":
    sys.exit(main())
