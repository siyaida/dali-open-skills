#!/usr/bin/env python3
"""Check that every copy.<lang>.json in a folder has the same key paths (and no empty strings).

The profile, website and film builders read the same keys in every language, so a key that exists in
one language and not in another becomes a blank or a crash in one deliverable only. Run this after
every copy edit.

    python check_copy_keys.py <root>/02-copy
    python check_copy_keys.py <root>/02-copy --pattern "copy.*.json" --allow-empty

Exit code 0 when all files match, 1 when they do not, 2 on bad input. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

FLAG_KEYS = {"to_confirm", "status", "basis"}   # flags, never printed; allowed to differ in content


def paths(node, prefix: str = "") -> dict[str, object]:
    """Flatten to {"a.b[0].c": leaf}. Lists keep their indices: the languages must match item for item."""
    out: dict[str, object] = {}
    if isinstance(node, dict):
        for k, v in node.items():
            out.update(paths(v, f"{prefix}.{k}" if prefix else k))
    elif isinstance(node, list):
        if not node:
            out[prefix + "[]"] = []
        for i, v in enumerate(node):
            out.update(paths(v, f"{prefix}[{i}]"))
    else:
        out[prefix] = node
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", type=Path, help="the 02-copy folder")
    ap.add_argument("--pattern", default="copy.*.json")
    ap.add_argument("--allow-empty", action="store_true", help="do not report empty strings")
    ns = ap.parse_args()

    files = sorted(ns.folder.glob(ns.pattern))
    if len(files) < 2:
        print(f"error: need at least two files matching {ns.pattern} in {ns.folder}", file=sys.stderr)
        return 2
    flat: dict[str, dict[str, object]] = {}
    for f in files:
        try:
            flat[f.name] = paths(json.loads(f.read_text(encoding="utf-8")))
        except json.JSONDecodeError as e:
            print(f"error: {f.name} is not valid JSON: {e}", file=sys.stderr)
            return 2

    def flagged(p: str) -> bool:
        return any(part.split("[")[0] in FLAG_KEYS for part in p.split("."))

    union = set().union(*(set(p for p in v if not flagged(p)) for v in flat.values()))
    problems = 0
    for name, keys in flat.items():
        mine = {p for p in keys if not flagged(p)}
        missing = sorted(union - mine)
        if missing:
            problems += len(missing)
            print(f"{name}: {len(missing)} key path(s) missing")
            for p in missing[:40]:
                print(f"   - {p}")
            if len(missing) > 40:
                print(f"   ... and {len(missing) - 40} more")
        if not ns.allow_empty:
            empty = sorted(p for p, v in keys.items() if isinstance(v, str) and not v.strip() and not flagged(p))
            for p in empty:
                print(f"{name}: empty string at {p}")
            problems += len(empty)
    print(f"{len(files)} files, {len(union)} shared key paths: " + ("OK" if not problems else f"{problems} problem(s)"))
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
