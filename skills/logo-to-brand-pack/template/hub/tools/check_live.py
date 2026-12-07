#!/usr/bin/env python3
"""Check a deployed hub from outside, the way a stranger would meet it. Run it after every deploy,
before you tell anyone the link.

    python check_live.py https://brand-hub.example                 # anonymous checks only
    python check_live.py https://brand-hub.example --with-codes    # also signs in with HUB_VIEW_CODE /
                                                                   # HUB_DOWNLOAD_CODE from the environment
    python check_live.py https://brand-hub.example --dry-run       # list the requests, send nothing

It only reads (GET) and signs in (POST /_gate/login, /_gate/unlock) on the hub you name. With
--manifest (default ../_deploy/hub-manifest.json) it also tries one real media file and one real
hand-over file. Codes are never printed. Exit 0 when every check passes. Standard library only.
"""
from __future__ import annotations

import argparse
import http.client
import json
import os
import sys
import urllib.parse
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAGE = {"Accept": "text/html,application/xhtml+xml", "User-Agent": "hub-check/1.0"}


def request(base: urllib.parse.SplitResult, path: str, method: str = "GET", headers: dict | None = None,
            form: dict | None = None, cookie: str = "") -> tuple[int, dict, str]:
    conn_cls = http.client.HTTPSConnection if base.scheme == "https" else http.client.HTTPConnection
    conn = conn_cls(base.netloc, timeout=30)
    h = {"User-Agent": "hub-check/1.0", **(headers or {})}
    if cookie:
        h["Cookie"] = cookie
    body = None
    if form is not None:
        body = urllib.parse.urlencode(form)
        h["Content-Type"] = "application/x-www-form-urlencoded"
    conn.request(method, path, body=body, headers=h)
    resp = conn.getresponse()
    data = resp.read(2048)
    hdrs = {k.lower(): v for k, v in resp.getheaders()}
    cookies = [v.split(";")[0] for k, v in resp.getheaders() if k.lower() == "set-cookie"]
    hdrs["_cookies"] = "; ".join(cookies)
    conn.close()
    return resp.status, hdrs, data.decode("utf-8", "replace")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("url", help="the hub's address, e.g. https://brand-hub.example")
    ap.add_argument("--with-codes", action="store_true", help="also sign in with HUB_VIEW_CODE and HUB_DOWNLOAD_CODE")
    ap.add_argument("--manifest", type=Path, default=HERE.parent / "_deploy" / "hub-manifest.json")
    ap.add_argument("--dry-run", action="store_true", help="print the planned requests and stop")
    ns = ap.parse_args()
    base = urllib.parse.urlsplit(ns.url.rstrip("/"))
    if base.scheme not in ("http", "https") or not base.netloc:
        print("error: give a full address such as https://brand-hub.example", file=sys.stderr)
        return 2

    media = dl_file = None
    if ns.manifest.exists():
        files = json.loads(ns.manifest.read_text(encoding="utf-8")).get("files", [])
        media = next((f["path"] for f in files if f["level"] == "view" and f["path"].startswith("/media/")), None)
        dl_file = next((f["path"] for f in files if f["level"] == "download" and f["path"].startswith("/downloads/files/")), None)

    plan = ["GET / (as a page, no cookie)", "GET / (as a script, no cookie)", "GET /_gate/", "GET /downloads/ (no cookie)"]
    if media:
        plan.append(f"GET {media} (no cookie)")
    if ns.with_codes:
        plan += ["POST /_gate/login (view code)", "GET / (view cookie)", "GET /downloads/ (view cookie)"]
        if media:
            plan += [f"GET {media} as an image (view cookie)", f"GET {media} as a page (view cookie)"]
        if dl_file:
            plan.append(f"GET {dl_file} (view cookie)")
        plan += ["POST /_gate/unlock (download code, if set)", "GET /downloads/ (download cookie)"]
        if dl_file:
            plan.append(f"GET {dl_file} (download cookie)")
    if ns.dry_run:
        print(f"would check {base.geturl()}:")
        print("\n".join(f"  {p}" for p in plan))
        return 0

    results: list[bool] = []

    def check(name: str, cond: bool, detail: str = "") -> None:
        results.append(cond)
        print(f"{'PASS' if cond else 'FAIL'}  {name}" + ("" if cond or not detail else f"  ({detail})"))

    s, h, _ = request(base, "/", headers=PAGE)
    check("/ sends a stranger to the sign-in page", s == 303 and h.get("location", "").startswith("/_gate/"), f"{s} {h.get('location', '')}")
    check("every response says noindex", "noindex" in h.get("x-robots-tag", ""), h.get("x-robots-tag", "missing"))
    s, h, _ = request(base, "/")
    check("/ without a page Accept header answers 401", s == 401, str(s))
    s, h, body = request(base, "/_gate/", headers=PAGE)
    check("the sign-in page loads", s == 200 and "/_gate/login" in body, str(s))
    s, h, _ = request(base, "/downloads/", headers=PAGE)
    check("/downloads/ is closed to a stranger", s in (303, 401), str(s))
    if media:
        s, h, _ = request(base, media)
        check("a media file is closed to a stranger", s == 401, str(s))

    if ns.with_codes:
        view, dl = os.environ.get("HUB_VIEW_CODE", "").strip(), os.environ.get("HUB_DOWNLOAD_CODE", "").strip()
        if not view:
            print("error: --with-codes needs HUB_VIEW_CODE in the environment", file=sys.stderr)
            return 2
        s, h, _ = request(base, "/_gate/login", "POST", form={"code": view, "next": "/"})
        vc = h["_cookies"]
        check("the view code signs in", s == 303 and "hub_pass=" in vc, str(s))
        s, h, _ = request(base, "/", headers=PAGE, cookie=vc)
        check("the hub opens with the view cookie", s == 200, str(s))
        s, h, _ = request(base, "/downloads/", headers=PAGE, cookie=vc)
        check("the view level is sent to the download-code page", s == 303 and "/_gate/downloads/" in h.get("location", ""), f"{s} {h.get('location', '')}")
        if media:
            s, h, _ = request(base, media, headers={"Sec-Fetch-Dest": "image"}, cookie=vc)
            check("a picture or video plays inside a page", s in (200, 206), str(s))
            s, h, _ = request(base, media, headers={"Sec-Fetch-Dest": "document", **PAGE}, cookie=vc)
            check("the same file opened on its own goes back to the hub", s == 303, str(s))
        if dl_file:
            s, h, _ = request(base, dl_file, cookie=vc)
            check("a hand-over file is refused at the view level", s == 403, str(s))
        if dl:
            s, h, _ = request(base, "/_gate/unlock", "POST", form={"code": dl, "next": "/downloads/"}, cookie=vc)
            both = "; ".join(x for x in (vc, h["_cookies"]) if x)
            check("the download code unlocks", s == 303 and "hub_dl=" in h["_cookies"], str(s))
            s, h, _ = request(base, "/downloads/", headers=PAGE, cookie=both)
            check("the downloads page opens", s == 200, str(s))
            if dl_file:
                s, h, _ = request(base, dl_file, cookie=both)
                check("a hand-over file downloads", s in (200, 206), str(s))
        else:
            print("note  HUB_DOWNLOAD_CODE not set: download-level checks skipped")

    bad = results.count(False)
    print(f"\n{len(results) - bad} passed, {bad} failed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
