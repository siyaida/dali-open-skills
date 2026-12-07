#!/usr/bin/env python3
"""Offline self-test for seo_geo_audit.py. No internet needed.

Serves the fictional Lumora site from tests/fixture on 127.0.0.1, runs `audit` against
version 1 (that run becomes the baseline), switches to version 2 (some fixes, one
regression) and runs `recheck`. Then it asserts the diff and the ticket mapping.

  python tests/selftest.py                 # run, print the result, delete the temp workspace
  python tests/selftest.py --keep          # keep the workspace and print its path
  python tests/selftest.py --copy-report examples/lumora-recheck-report.md
"""
from __future__ import annotations

import argparse
import http.server
import json
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
SCRIPT = SKILL / "scripts" / "seo_geo_audit.py"
STATE = {"v": "v1"}
ROUTES = {"/": "index.html", "/en": "en.html", "/about": "about.html", "/pricing": "pricing.html",
          "/robots.txt": "robots.txt", "/sitemap.xml": "sitemap.xml", "/llms.txt": "llms.txt"}
TYPES = {".html": "text/html; charset=utf-8", ".txt": "text/plain; charset=utf-8", ".xml": "application/xml"}


class Handler(http.server.BaseHTTPRequestHandler):
    def _file(self) -> Path | None:
        name = ROUTES.get(self.path.split("?")[0])
        if not name:
            return None
        for version in dict.fromkeys([STATE["v"], "v1"]):
            f = HERE / "fixture" / version / name
            if f.exists():
                return f
        return None

    def _send(self, head_only: bool):
        if "PerplexityBot" in self.headers.get("User-Agent", ""):   # simulate a CDN bot rule
            code, body, ctype = 403, b"blocked by a bot rule", "text/plain"
        else:
            f = self._file()
            if f:
                code, body, ctype = 200, f.read_bytes(), TYPES[f.suffix]
            else:
                code, body, ctype = 404, b"<!doctype html><title>Not found</title><h1>404</h1>", TYPES[".html"]
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if not head_only:
            self.wfile.write(body)

    def do_GET(self):  # noqa: N802
        self._send(False)

    def do_HEAD(self):  # noqa: N802
        self._send(True)

    def log_message(self, *args):
        pass


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--keep", action="store_true", help="keep the temporary workspace")
    ap.add_argument("--copy-report", help="copy the recheck report to this path")
    a = ap.parse_args()
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    ws = Path(tempfile.mkdtemp(prefix="seo-geo-selftest-"))
    common = ["--config", str(SKILL / "sites" / "lumora.json"), "--site", "lumora", "--workspace", str(ws),
              "--base", f"http://127.0.0.1:{port}", "--delay", "0", "--timeout", "5"]

    def run(mode: str) -> subprocess.CompletedProcess:
        p = subprocess.run([sys.executable, str(SCRIPT), mode, *common], capture_output=True, text=True,
                           encoding="utf-8")
        print(p.stdout.strip())
        if p.returncode != 0:
            print(p.stderr, file=sys.stderr)
            raise SystemExit(f"{mode} exited with {p.returncode}")
        return p

    try:
        STATE["v"] = "v1"
        run("audit")
        STATE["v"] = "v2"
        run("recheck")
        latest = sorted((ws / "lumora" / "runs").glob("*-recheck.json"))[-1]
        data = json.loads(latest.read_text(encoding="utf-8"))
        fixed, regressed = set(data["diff"]["fixed"]), set(data["diff"]["regressed"])
        tickets = {f"{r['id']}@{r['scope']}": r.get("ticket", "") for r in data["results"]}
        expect_fixed = {"llms.present@site", "ai.robots.Claude-SearchBot@site", "price.consistency@site",
                        "page.hreflang@/", "leak.forbidden-hosts@site"}
        expect_regressed = {"locale.lang-matches@/en", "locale.twins@/en"}
        problems = [f"not fixed: {k}" for k in expect_fixed - fixed]
        problems += [f"not regressed: {k}" for k in expect_regressed - regressed]
        for k, want in {"locale.lang-matches@/en": "LUM-003", "page.status@/blog": "LUM-008",
                        "page.description@/about": "LUM-002", "entity.organization@site": "LUM-005"}.items():
            if tickets.get(k) != want:
                problems.append(f"{k} mapped to {tickets.get(k)!r}, expected {want}")
        report = sorted((ws / "lumora" / "reports").glob("*-recheck.md"))[-1]
        if a.copy_report:
            shutil.copy(report, a.copy_report)
        if problems:
            print("SELFTEST FAILED\n  " + "\n  ".join(problems))
            return 1
        print(f"SELFTEST OK: {len(fixed)} fixed, {len(regressed)} regressed, tickets mapped. Report: {report}")
        return 0
    finally:
        srv.shutdown()
        if a.keep:
            print(f"Workspace kept: {ws}")
        else:
            shutil.rmtree(ws, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
