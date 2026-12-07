#!/usr/bin/env python3
"""Poll a URL until the app answers, or fail loudly.

Never report "ready" on a silent failure: on timeout this prints the command to
inspect the logs and exits non-zero.

Usage:
  python wait_ready.py http://localhost:3000/login [--timeout 300] [--interval 5]
                       [--expect 200,302] [--logs-hint "docker compose logs --tail 200 web"]

Exit codes: 0 ready, 1 usage error, 2 timed out. Python 3.10+, stdlib only.
"""
from __future__ import annotations

import argparse
import sys
import time
import urllib.error
import urllib.request


def status(url: str, timeout: float) -> int | None:
    req = urllib.request.Request(url, method="GET", headers={"User-Agent": "wait-ready/1.0"})

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):  # report 3xx as-is
            return None

    opener = urllib.request.build_opener(NoRedirect)
    try:
        with opener.open(req, timeout=timeout) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except (urllib.error.URLError, OSError, TimeoutError):
        return None


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("url")
    ap.add_argument("--timeout", type=float, default=300, help="seconds before giving up (default 300)")
    ap.add_argument("--interval", type=float, default=5, help="seconds between polls (default 5)")
    ap.add_argument("--expect", default="200,301,302,303,307,308",
                    help="comma-separated acceptable status codes")
    ap.add_argument("--logs-hint", default="docker compose logs --tail 200",
                    help="command printed on failure")
    a = ap.parse_args(argv)
    try:
        expect = {int(x) for x in a.expect.split(",") if x.strip()}
    except ValueError:
        print("error: --expect must be numbers", file=sys.stderr)
        return 1
    deadline = time.monotonic() + a.timeout
    last = None
    while time.monotonic() < deadline:
        last = status(a.url, min(a.interval * 2, 30))
        if last in expect:
            print(f"ready: {a.url} -> {last}")
            return 0
        print(f"waiting: {a.url} -> {last or 'no answer'}", flush=True)
        time.sleep(a.interval)
    print(f"NOT READY after {a.timeout:.0f}s: {a.url} -> {last or 'no answer'}", file=sys.stderr)
    print(f"inspect: {a.logs_hint}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
