#!/usr/bin/env python3
"""Create a demo .env from .env.example with fresh random secrets.

Only secrets the app issues to itself get a random value (AUTH_SECRET,
NEXTAUTH_SECRET, *_ENCRYPT_SECRET, *_SALT, CRON_SECRET, INTERNAL_API_KEY,
*_VERIFICATION_TOKEN, ...), and only when the example value is empty or a
placeholder. Third-party keys (LLM, OAuth, analytics, queues) are never faked:
a random value would make the app believe the integration is configured. They
are listed so you can fill them, or pass --generate KEY for one the app issues.
Keys left empty are listed too: apps that validate env at boot will not start
without them.

Secret values are never printed.

Usage:
  python gen_env.py apps/web/.env.example --out apps/web/.env [--set KEY=VALUE ...]
                    [--generate KEY ...] [--dry-run] [--force]

Exit codes: 0 written (or dry run), 1 error. Python 3.10+, stdlib only.
"""
from __future__ import annotations

import argparse
import os
import re
import secrets
import sys
from pathlib import Path

SECRET_LIKE = re.compile(r"(SECRET|_KEY$|^KEY$|TOKEN|SALT|PASSWORD|PASSWD|PRIVATE|SIGNING)", re.I)
SELF_ISSUED = re.compile(
    r"((^|_)(NEXT)?AUTH_(SECRET|KEY|SALT)$|"
    r"(^|_)(SESSION|JWT|COOKIE|CSRF|CRON|INTERNAL(_API)?)_(SECRET|KEY|TOKEN|SALT)$|"
    r"ENCRYPT(ION)?_(SECRET|KEY|SALT)$|_SALT$|^SALT$|^SECRET_KEY(_BASE)?$|^APP_SECRET$|"
    r"HTTP_TOKEN$|VERIFICATION_TOKEN$|CLIENT_STATE$)", re.I)
PLACEHOLDER = re.compile(r"^(|changeme|change-me|your[-_].*|<.*>|xxx+|replace[-_]?me|todo|\.\.\.)$", re.I)
LINE = re.compile(r"^\s*(export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$")


def unquote(v: str) -> str:
    v = v.strip()
    if " #" in v and not v.startswith(("'", '"')):
        v = v.split(" #", 1)[0].strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"":
        v = v[1:-1]
    return v


def build(example: str, overrides: dict[str, str], extra: set[str]
          ) -> tuple[str, list[str], list[str], list[str]]:
    out, generated, provider, empty = [], [], [], []
    seen = set()
    for raw in example.splitlines():
        m = LINE.match(raw)
        if not m:
            out.append(raw)
            continue
        key, val = m.group(2), unquote(m.group(3))
        seen.add(key)
        if key in overrides:
            out.append(f"{key}={overrides[key]}")
            continue
        if PLACEHOLDER.match(val) and (SELF_ISSUED.search(key) or key in extra):
            nbytes = 16 if "SALT" in key.upper() else 32
            out.append(f"{key}={secrets.token_hex(nbytes)}")
            generated.append(key)
            continue
        if PLACEHOLDER.match(val):
            (provider if SECRET_LIKE.search(key) else empty).append(key)
        out.append(raw)
    for key, val in overrides.items():
        if key not in seen:
            out.append(f"{key}={val}")
    return "\n".join(out) + "\n", generated, provider, empty


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("example", help="path to .env.example")
    ap.add_argument("--out", help="where to write (default: .env next to the example)")
    ap.add_argument("--set", action="append", default=[], metavar="KEY=VALUE",
                    help="force a value (repeatable); not printed")
    ap.add_argument("--generate", action="append", default=[], metavar="KEY",
                    help="also generate a random value for this self-issued key (repeatable)")
    ap.add_argument("--dry-run", action="store_true", help="show what would happen, write nothing")
    ap.add_argument("--force", action="store_true", help="overwrite an existing output file")
    a = ap.parse_args(argv)
    src = Path(a.example)
    if not src.is_file():
        print(f"error: {src} not found", file=sys.stderr)
        return 1
    dst = Path(a.out) if a.out else src.with_name(".env")
    overrides = {}
    for kv in a.set:
        if "=" not in kv:
            print(f"error: --set expects KEY=VALUE, got {kv!r}", file=sys.stderr)
            return 1
        k, v = kv.split("=", 1)
        overrides[k.strip()] = v
    text, generated, provider, empty = build(src.read_text(encoding="utf-8"), overrides,
                                             set(a.generate))
    print(f"generated secrets ({len(generated)}): {', '.join(generated) or '-'}")
    print(f"forced by --set ({len(overrides)}): {', '.join(overrides) or '-'}")
    print(f"provider secrets left empty ({len(provider)}): {', '.join(provider) or '-'}")
    print(f"other keys left empty ({len(empty)}): {', '.join(empty) or '-'}")
    if empty:
        print("note: fill the empty keys the app validates at boot, or it may exit with an opaque error.")
    if a.dry_run:
        print(f"dry run: would write {dst}")
        return 0
    if dst.exists() and not a.force:
        print(f"error: {dst} exists; use --force to overwrite", file=sys.stderr)
        return 1
    dst.write_text(text, encoding="utf-8")
    try:
        os.chmod(dst, 0o600)
    except OSError:
        pass
    print(f"wrote {dst} (keep it out of git)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
