#!/usr/bin/env python3
"""Sum what a brand-pack run spent on paid generative calls, per agent and per provider, against the caps.

Every agent appends one JSON line per paid call to <its folder>/_work/spend.jsonl:
    {"ts": "2026-12-07T10:12:00Z", "agent": "images", "provider": "fal", "model": "...", "job": "image", "usd": 0.04, "note": "hero-1 take 2"}
This script reads all of them (including lines left by an agent that died and was resumed, which is
why agents log as they go), compares each agent with its cap from args.json, and cross-checks the
spend_usd each agent reported in _reports/<role>.json.

    python spend_report.py <root>
    python spend_report.py <root> --args <root>/00-source/args.json --json

Standard library only. Exit 1 if an agent is over its cap.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

# Which cap in args.caps limits which agent.
CAP_KEYS = {"images": ["imagesUsd"], "film": ["videoUsd", "voiceUsd"], "bumper": ["soundUsd"]}
DEFAULT_CAPS = {"imagesUsd": 8, "videoUsd": 30, "voiceUsd": 5, "soundUsd": 3}
OTHER_CAP = 2.0   # brand, copy and the rest


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", type=Path)
    ap.add_argument("--args", type=Path, help="args.json (default <root>/00-source/args.json if present)")
    ap.add_argument("--json", action="store_true")
    ns = ap.parse_args()
    if not ns.root.is_dir():
        print(f"error: not a folder: {ns.root}", file=sys.stderr)
        return 2
    args_path = ns.args or ns.root / "00-source" / "args.json"
    caps = dict(DEFAULT_CAPS)
    if args_path.exists():
        caps.update(json.loads(args_path.read_text(encoding="utf-8")).get("caps") or {})

    by_agent: dict[str, float] = defaultdict(float)
    by_provider: dict[str, float] = defaultdict(float)
    calls = bad = 0
    for log in sorted(ns.root.rglob("_work/spend.jsonl")):
        if "node_modules" in log.parts:
            continue
        for n, line in enumerate(log.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
                usd = float(row.get("usd") or 0)
            except (json.JSONDecodeError, TypeError, ValueError):
                bad += 1
                print(f"warning: unreadable line {n} in {log.relative_to(ns.root).as_posix()}", file=sys.stderr)
                continue
            agent = row.get("agent") or log.parent.parent.name
            by_agent[agent] += usd
            by_provider[row.get("provider") or "unknown"] += usd
            calls += 1

    reported = {}
    for rep in sorted((ns.root / "_reports").glob("*.json")) if (ns.root / "_reports").exists() else []:
        try:
            reported[rep.stem] = float(json.loads(rep.read_text(encoding="utf-8")).get("spend_usd") or 0)
        except (json.JSONDecodeError, ValueError, TypeError):
            pass

    over = []
    rows = []
    for agent in sorted(set(by_agent) | set(reported)):
        cap = sum(caps.get(k, 0) for k in CAP_KEYS[agent]) if agent in CAP_KEYS else OTHER_CAP
        logged = round(by_agent.get(agent, 0.0), 4)
        if logged > cap:
            over.append(agent)
        rows.append({"agent": agent, "logged_usd": logged, "reported_usd": reported.get(agent), "cap_usd": cap})
    total = round(sum(by_agent.values()), 2)

    if ns.json:
        print(json.dumps({"total_usd": total, "calls": calls, "agents": rows,
                          "providers": {k: round(v, 4) for k, v in by_provider.items()}, "over_cap": over}, indent=2))
    else:
        print(f"{'agent':10} {'logged':>9} {'reported':>9} {'cap':>7}")
        for r in rows:
            rep = "-" if r["reported_usd"] is None else f"{r['reported_usd']:.2f}"
            flag = "  OVER CAP" if r["agent"] in over else ("  report differs" if r["reported_usd"] is not None and abs(r["reported_usd"] - r["logged_usd"]) > 0.01 else "")
            print(f"{r['agent']:10} {r['logged_usd']:9.2f} {rep:>9} {r['cap_usd']:7.2f}{flag}")
        print(f"\nTotal logged: USD {total:.2f} across {calls} paid calls" + (f" ({bad} unreadable lines)" if bad else ""))
        for prov, usd in sorted(by_provider.items(), key=lambda kv: -kv[1]):
            print(f"  {prov}: USD {usd:.2f}")
        print("Cloud GPU cost (Runpod) is not in these logs: read BUMPER-NOTES.md.")
    return 1 if over else 0


if __name__ == "__main__":
    sys.exit(main())
