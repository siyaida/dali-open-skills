#!/usr/bin/env python3
"""Smoke checks for a PostHog integration.

Subcommands
  bundle DIR          scan a build output for PostHog keys (offline). Fails on any phx_/phs_ secret.
  proxy  BASE_URL     GET <base><prefix>/static/array.js through your reverse proxy (read-only).
  event  BASE_URL     send one test event through <base><prefix>/i/v0/e/ (dry run unless --send).

The token for `event` is read from POSTHOG_PROJECT_TOKEN (or --token-env NAME); it is never printed.
Stdlib only, Python 3.10+.

Examples
  posthog_smoke.py bundle dist/
  posthog_smoke.py proxy https://app.fieldnote.example --prefix /ingest --dry-run
  posthog_smoke.py event https://app.fieldnote.example --prefix /ingest            # prints the request
  posthog_smoke.py event https://app.fieldnote.example --prefix /ingest --send     # actually sends
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path

UA = "posthog-integration-studio-smoke/2.0"
TEXT_EXT = {".js", ".mjs", ".cjs", ".html", ".htm", ".json", ".map", ".txt", ".css"}
KEY_RE = re.compile(r"\b(ph[cxs])_[A-Za-z0-9]{20,}\b")
DIRECT_HOST_RE = re.compile(r"https://(us|eu)(-assets)?\.i\.posthog\.com")


def join(base: str, prefix: str, path: str) -> str:
    return base.rstrip("/") + ("/" + prefix.strip("/") if prefix.strip("/") else "") + path


def cmd_bundle(a: argparse.Namespace) -> int:
    root = Path(a.dir)
    if not root.is_dir():
        sys.exit(f"error: not a directory: {root}")
    found: dict[str, set[str]] = {"phc": set(), "phx": set(), "phs": set()}
    where: dict[str, list[str]] = {"phc": [], "phx": [], "phs": []}
    direct_hosts: list[str] = []
    scanned = 0
    for p in root.rglob("*"):
        if not p.is_file() or p.suffix.lower() not in TEXT_EXT or p.stat().st_size > 20_000_000:
            continue
        if not a.include_maps and p.suffix == ".map":
            continue
        scanned += 1
        text = p.read_text(encoding="utf-8", errors="replace")
        for m in KEY_RE.finditer(text):
            kind = m.group(1)
            found[kind].add(m.group(0))
            if len(where[kind]) < 10:
                where[kind].append(str(p.relative_to(root)))
        if DIRECT_HOST_RE.search(text) and len(direct_hosts) < 10:
            direct_hosts.append(str(p.relative_to(root)))

    print(f"scanned {scanned} file(s) under {root}")
    rc = 0
    if found["phc"]:
        tokens = sorted(found["phc"])
        print(f"[OK  ] project token(s) present: {', '.join(t[:8] + '...' for t in tokens)}")
        if len(tokens) > 1:
            print("[WARN] more than one project token in the bundle; check env per build (G08)")
    else:
        print("[WARN] no phc_ token found; PostHog may be disabled in this build (G12)")
    for kind in ("phx", "phs"):
        if found[kind]:
            rc = 1
            print(f"[FAIL] {len(found[kind])} {kind}_ secret key(s) in the bundle, e.g. in {where[kind][0]} (G13)")
            print("       Rotate the key in PostHog now, then remove it from public env vars.")
    if direct_hosts:
        print(f"[INFO] direct *.i.posthog.com URLs in {len(direct_hosts)} file(s), e.g. {direct_hosts[0]}; "
              "fine if hosting is 'direct', otherwise api_host should be the proxy path (G01)")
    return rc


def http(method: str, url: str, body: bytes | None = None, headers: dict | None = None, timeout: int = 15):
    req = urllib.request.Request(url, data=body, method=method, headers={"User-Agent": UA, **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, dict(r.headers), r.read(4096)
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers or {}), e.read(4096) if e.fp else b""
    except urllib.error.URLError as e:
        sys.exit(f"error: could not reach {url}: {e.reason}")


def cmd_proxy(a: argparse.Namespace) -> int:
    url = join(a.base, a.prefix, "/static/array.js")
    if a.dry_run:
        print(f"dry run: would GET {url}")
        return 0
    status, headers, body = http("GET", url, timeout=a.timeout)
    ctype = headers.get("Content-Type", headers.get("content-type", ""))
    print(f"GET {url} -> {status} ({ctype or 'no content type'}, {len(body)} bytes read)")
    if status == 200 and "javascript" in ctype:
        print("[OK  ] static assets are proxied")
        return 0
    if status in (301, 302, 307, 308):
        print("[FAIL] redirect: check trailing-slash handling or the proxy prefix")
    elif status in (502, 503, 504):
        print("[FAIL] gateway error: check SNI and the upstream Host header (G02) and reload the server (G04)")
    elif status == 404:
        print("[FAIL] 404: /static must go to the <region>-assets host (G03), or the prefix is wrong")
    elif status in (520, 521, 522, 525, 526):
        print("[FAIL] Cloudflare origin error: check the SSL mode against the origin (G05)")
    else:
        print("[FAIL] unexpected response; see proxy-configs.md")
    return 1


def cmd_event(a: argparse.Namespace) -> int:
    url = join(a.base, a.prefix, "/i/v0/e/")
    token = os.environ.get(a.token_env, "")
    if not token:
        sys.exit(f"error: {a.token_env} is not set")
    if not token.startswith("phc_"):
        sys.exit(f"error: {a.token_env} must be a phc_ project token (G13)")
    distinct_id = f"studio-smoke-{uuid.uuid4().hex[:12]}"
    payload = {
        "api_key": token,
        "event": a.event,
        "distinct_id": distinct_id,
        "properties": {
            "$process_person_profile": False,  # do not create a person for the test
            "source": "posthog-integration-studio",
        },
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    shown = {**payload, "api_key": token[:4] + "..."}
    if not a.send:
        print(f"dry run (add --send to send): POST {url}")
        print(json.dumps(shown, indent=2))
        return 0
    status, _, body = http("POST", url, json.dumps(payload).encode(), {"Content-Type": "application/json"},
                           timeout=a.timeout)
    print(f"POST {url} -> {status} {body[:200].decode('utf-8', 'replace')}")
    if status == 200:
        print(f"[OK  ] accepted. In PostHog Activity, search distinct_id {distinct_id}; allow up to 90s (G09)")
        return 0
    print("[FAIL] not accepted: check region vs token (G08) and the proxy catch-all route")
    return 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("bundle", help="scan a build directory for PostHog keys (offline)")
    p.add_argument("dir")
    p.add_argument("--include-maps", action="store_true", help="also scan .map files")
    p.set_defaults(fn=cmd_bundle)

    p = sub.add_parser("proxy", help="GET the proxied static script (read-only request)")
    p.add_argument("base", help="site origin, e.g. https://app.fieldnote.example")
    p.add_argument("--prefix", default="/ingest")
    p.add_argument("--timeout", type=int, default=15)
    p.add_argument("--dry-run", action="store_true", help="print the URL without requesting it")
    p.set_defaults(fn=cmd_proxy)

    p = sub.add_parser("event", help="send one test event (dry run unless --send)")
    p.add_argument("base", help="site origin with proxy, or https://eu.i.posthog.com with --prefix ''")
    p.add_argument("--prefix", default="/ingest")
    p.add_argument("--event", default="studio smoke test")
    p.add_argument("--token-env", default="POSTHOG_PROJECT_TOKEN")
    p.add_argument("--timeout", type=int, default=15)
    p.add_argument("--send", action="store_true", help="actually send; requires the user's approval")
    p.set_defaults(fn=cmd_event)

    a = ap.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
