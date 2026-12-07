#!/usr/bin/env python3
"""Compare the functional DOM contract of the original and the rebranded app, page by page.

Text, colours and images are expected to change in a rebrand; these must not:
element ids, form fields and actions, input names and types, data-testid hooks,
internal links (routes) and the number of buttons. The script loads each route in
both apps with headless Chromium, extracts that contract, diffs it, counts console
errors, and saves full-page screenshots side by side for a human look.

A base/head value can be a URL (a running dev server) or a local folder of static
files (served automatically on a free port).

Usage:
  python dom_contract.py --base http://localhost:3001 --head http://localhost:3000
        [--route / --route /login ...] [--out verify-shots] [--width 1280] [--height 800] [--json]

Requires: pip install playwright && python -m playwright install chromium
Optional: Pillow, for a changed-pixel percentage per route.
Exit codes: 0 contract identical, 1 usage or setup error, 2 differences to review.
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import socketserver
import sys
import threading
from pathlib import Path

EXTRACT = """() => {
  const q = s => Array.from(document.querySelectorAll(s));
  const internal = h => h && !/^(https?:)?\\/\\//i.test(h) || (h || '').startsWith(location.origin);
  return {
    ids: q('[id]').map(e => e.id).sort(),
    names: q('[name]').map(e => e.tagName.toLowerCase() + ':' + e.getAttribute('name')).sort(),
    testids: q('[data-testid],[data-test],[data-cy]').map(e =>
      e.getAttribute('data-testid') || e.getAttribute('data-test') || e.getAttribute('data-cy')).sort(),
    forms: q('form').map(f => (f.getAttribute('method') || 'get').toLowerCase() + ' ' +
      (f.getAttribute('action') || '') + ' [' + Array.from(f.elements).map(e =>
        (e.name || '') + ':' + (e.type || e.tagName.toLowerCase())).sort().join(',') + ']').sort(),
    inputs: q('input,select,textarea').map(e =>
      (e.name || e.id || '?') + ':' + (e.type || e.tagName.toLowerCase())).sort(),
    internal_links: q('a[href]').map(a => a.getAttribute('href')).filter(internal).sort(),
    buttons: [String(q('button,[role=button],input[type=submit],input[type=button]').length)],
  };
}"""


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args, **kwargs):  # keep the report readable
        pass


def serve_folder(folder: Path) -> tuple[str, socketserver.TCPServer]:
    handler = functools.partial(_QuietHandler, directory=str(folder))
    srv = socketserver.TCPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{srv.server_address[1]}", srv


def resolve(target: str, servers: list) -> str:
    p = Path(target)
    if p.is_dir():
        url, srv = serve_folder(p.resolve())
        servers.append(srv)
        return url
    return target.rstrip("/")


def pixel_diff(a: Path, b: Path) -> float | None:
    try:
        from PIL import Image, ImageChops
    except ImportError:
        return None
    ia, ib = Image.open(a).convert("RGB"), Image.open(b).convert("RGB")
    w, h = min(ia.width, ib.width), min(ia.height, ib.height)
    diff = ImageChops.difference(ia.crop((0, 0, w, h)), ib.crop((0, 0, w, h))).convert("L")
    changed = sum(1 for px in diff.getdata() if px > 24)
    return round(100 * changed / max(1, w * h), 2)


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--base", required=True, help="original app: URL or static folder")
    ap.add_argument("--head", required=True, help="rebranded app: URL or static folder")
    ap.add_argument("--route", action="append", default=[], help="path to check (repeatable, default /)")
    ap.add_argument("--out", default="verify-shots", help="screenshot folder (default verify-shots/)")
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--height", type=int, default=800)
    ap.add_argument("--json", action="store_true", help="print JSON")
    a = ap.parse_args(argv)
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("error: needs Playwright: pip install playwright && python -m playwright install chromium",
              file=sys.stderr)
        return 1
    routes = a.route or ["/"]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    servers: list = []
    report = []
    try:
        base, head = resolve(a.base, servers), resolve(a.head, servers)
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            for route in routes:
                row = {"route": route, "diff": {}, "console_errors": {}, "shots": {}}
                contracts = {}
                for label, root in (("base", base), ("head", head)):
                    page = browser.new_page(viewport={"width": a.width, "height": a.height})
                    errors: list[str] = []
                    page.on("console", lambda m, e=errors: e.append(m.text) if m.type == "error" else None)
                    page.on("pageerror", lambda exc, e=errors: e.append(str(exc)))
                    page.goto(root + (route if route.startswith("/") else "/" + route),
                              wait_until="networkidle")
                    contracts[label] = page.evaluate(EXTRACT)
                    slug = route.strip("/").replace("/", "_") or "home"
                    shot = out / f"{slug}.{label}.png"
                    page.screenshot(path=str(shot), full_page=True)
                    row["shots"][label] = str(shot)
                    row["console_errors"][label] = len(errors)
                    page.close()
                for key in contracts["base"]:
                    b, h = contracts["base"][key], contracts["head"][key]
                    if b != h:
                        row["diff"][key] = {"removed": sorted(set(b) - set(h)),
                                            "added": sorted(set(h) - set(b))}
                row["changed_pixels_pct"] = pixel_diff(Path(row["shots"]["base"]),
                                                       Path(row["shots"]["head"]))
                report.append(row)
            browser.close()
    except Exception as e:  # noqa: BLE001 - surface any browser/setup error plainly
        print(f"error: {e}", file=sys.stderr)
        return 1
    finally:
        for s in servers:
            s.shutdown()
    problems = [r for r in report if r["diff"] or r["console_errors"]["head"] > r["console_errors"]["base"]]
    if a.json:
        print(json.dumps({"verdict": "REVIEW" if problems else "PASS", "routes": report}, indent=2))
    else:
        print(f"# DOM contract: {a.base} vs {a.head}\n")
        print(f"**Verdict: {'REVIEW' if problems else 'PASS'}**\n")
        for r in report:
            px = r["changed_pixels_pct"]
            print(f"## {r['route']}  (console errors base {r['console_errors']['base']}, "
                  f"rebrand {r['console_errors']['head']}; changed pixels "
                  f"{'n/a' if px is None else str(px) + '%'})")
            print(f"screenshots: {r['shots']['base']} | {r['shots']['head']}")
            if not r["diff"]:
                print("contract identical\n")
            for k, d in r["diff"].items():
                print(f"- {k}: removed {d['removed'][:10]} added {d['added'][:10]}")
            print()
    return 2 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
