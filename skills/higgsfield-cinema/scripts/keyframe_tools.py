#!/usr/bin/env python3
"""Local keyframe helpers: no AI, no cost.

Commands
  crop IN OUT --aspect 9:16 [--focus 0.5,0.4]   center (or focus-point) crop to the film aspect
  commons "File:Name.jpg" OUT --contact C        fetch a Wikimedia Commons photo + write its credit file
  svg2png IN.svg OUT.png [--size 1200]           rasterise a vector logo (Playwright, rsvg-convert or Inkscape)
  emergence LOGO.png OUT.jpg [--aspect 16:9]     "logo emergence" keyframe: glow + halo + particles + mark

Wikimedia requires an identifying User-Agent with real contact details (an email or URL of
the person running the script); generic or missing agents get HTTP 403. Pass yours with
--contact; this script never invents one.
"""
from __future__ import annotations

import argparse
import html
import json
import random
import re
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hf_common import VERSION, dims_for_aspect, utf8_stdout  # noqa: E402


def hex_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def need_pillow():
    try:
        from PIL import Image  # noqa: F401
    except ImportError:
        sys.exit("error: Pillow is required: python -m pip install pillow")


# ---------------------------------------------------------------- crop
def crop(src: Path, dst: Path, aspect: str, focus: tuple[float, float] = (0.5, 0.5)) -> Path:
    need_pillow()
    from PIL import Image
    aw, ah = (int(x) for x in aspect.split(":"))
    with Image.open(src) as im:
        im = im.convert("RGB")
        w, h = im.size
        tw = round(h * aw / ah)
        if tw <= w:
            left = min(max(0, round(focus[0] * w - tw / 2)), w - tw)
            box = (left, 0, left + tw, h)
        else:
            th = round(w * ah / aw)
            top = min(max(0, round(focus[1] * h - th / 2)), h - th)
            box = (0, top, w, top + th)
        dst.parent.mkdir(parents=True, exist_ok=True)
        im.crop(box).save(dst, quality=94)
    print(f"{dst}  ({box[2] - box[0]}x{box[3] - box[1]}, from {w}x{h})")
    return dst


# ---------------------------------------------------------------- Wikimedia Commons
def strip_html(s: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


def commons(title: str, out: Path, contact: str, width: int) -> Path:
    if not contact or "@" not in contact and "://" not in contact:
        sys.exit("error: --contact must be your email or a URL where you can be reached "
                 "(Wikimedia User-Agent policy). Ask the user; do not invent one.")
    ua = f"higgsfield-cinema-keyframes/{VERSION} ({contact}) python-urllib/{sys.version_info[0]}.{sys.version_info[1]}"
    if not title.startswith("File:"):
        title = "File:" + title
    q = urllib.parse.urlencode({"action": "query", "format": "json", "prop": "imageinfo", "titles": title,
                                "iiprop": "url|size|extmetadata", "iiurlwidth": str(width)})
    req = urllib.request.Request(f"https://commons.wikimedia.org/w/api.php?{q}", headers={"User-Agent": ua})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.loads(r.read().decode("utf-8"))
    page = next(iter(data["query"]["pages"].values()))
    if "imageinfo" not in page:
        sys.exit(f"error: no such file on Commons: {title}")
    info = page["imageinfo"][0]
    meta = info.get("extmetadata", {})
    url = info.get("thumburl") or info["url"]
    req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept": "image/*"})
    out.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(req, timeout=120) as r, out.open("wb") as fh:
        shutil.copyfileobj(r, fh)
    credit = out.with_suffix(out.suffix + ".credit.txt")
    lic = strip_html(meta.get("LicenseShortName", {}).get("value", "")) or "UNKNOWN - check the file page"
    credit.write_text("\n".join([
        f"Source: Wikimedia Commons, {title}",
        f"Page: {info.get('descriptionurl', 'https://commons.wikimedia.org/wiki/' + urllib.parse.quote(title))}",
        f"Author: {strip_html(meta.get('Artist', {}).get('value', '')) or 'see the file page'}",
        f"License: {lic}",
        f"License URL: {meta.get('LicenseUrl', {}).get('value', '')}",
        f"Retrieved: {date.today().isoformat()}",
        "Attribution is required for CC BY and CC BY-SA files: put this credit in the film's",
        "end card or description. CC0 / public-domain files need none, but keep this record.",
    ]) + "\n", encoding="utf-8")
    print(f"{out}\n{credit}\nlicense: {lic}")
    return out


# ---------------------------------------------------------------- SVG -> PNG
def svg_to_png(svg: Path, dst: Path, size: int = 1200) -> Path:
    """Try Playwright (headless Chromium), then rsvg-convert, then Inkscape."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    try:
        from playwright.sync_api import sync_playwright
        page_html = ("<!doctype html><html><head><meta charset='utf-8'><style>html,body{margin:0;"
                     f"background:transparent}}svg{{display:block;width:{size}px;height:auto}}</style></head>"
                     f"<body>{svg.read_text(encoding='utf-8')}</body></html>")
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": size, "height": size})
            page.set_content(page_html, wait_until="load")  # set_content, not file:// (sandboxed browsers)
            page.locator("svg").first.screenshot(path=str(dst), omit_background=True)
            browser.close()
        return dst
    except Exception as e:  # not installed, or no browser downloaded
        reason = str(e).splitlines()[0][:120]
    for tool, cmd in (("rsvg-convert", ["rsvg-convert", "-w", str(size), "-o", str(dst), str(svg)]),
                      ("inkscape", ["inkscape", str(svg), "--export-type=png", f"--export-filename={dst}",
                                    f"--export-width={size}"])):
        if shutil.which(tool):
            subprocess.run(cmd, check=True)
            return dst
    sys.exit(f"error: cannot rasterise SVG ({reason}). Install one of: "
             "`python -m pip install playwright && python -m playwright install chromium`, "
             "librsvg (rsvg-convert) or Inkscape - or export a PNG from your design tool.")


# ---------------------------------------------------------------- logo emergence keyframe
def emergence(logo: Path, out: Path, aspect: str, bg: str, glow: str, scale: float, soften: float,
              particles: int, seed: int) -> Path:
    need_pillow()
    from PIL import Image, ImageDraw, ImageFilter
    W, H = dims_for_aspect(aspect)
    bgc, gc = hex_rgb(bg), hex_rgb(glow)
    canvas = Image.new("RGBA", (W, H), (*bgc, 255))
    cx, cy = W // 2, H // 2
    max_r = int((cx ** 2 + cy ** 2) ** 0.5)
    grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(grad)
    for i in range(60):
        r = int(max_r * (1 - i / 60))
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(*gc, int(70 * i / 60)), width=6)
    canvas = Image.alpha_composite(canvas, grad.filter(ImageFilter.GaussianBlur(40)))
    halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)
    base = min(W, H)
    for i in range(36):
        rr = int(base * 0.36 * (1 - i / 36))
        hd.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=(*gc, int(120 * i / 36)))
    canvas = Image.alpha_composite(canvas, halo.filter(ImageFilter.GaussianBlur(int(base * 0.06))))
    with Image.open(logo) as icon:
        icon = icon.convert("RGBA")
        th = int(base * scale)
        tw = int(th * icon.width / icon.height)
        icon = icon.resize((tw, th), Image.LANCZOS)
        if soften > 0:
            icon = icon.filter(ImageFilter.GaussianBlur(soften))
        canvas.alpha_composite(icon, ((W - tw) // 2, (H - th) // 2))
    sparks = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sparks)
    rnd = random.Random(seed)
    for _ in range(particles):
        sx, sy, sr = rnd.randint(0, W), rnd.randint(0, H), rnd.randint(2, 6)
        sd.ellipse((sx - sr, sy - sr, sx + sr, sy + sr), fill=(*gc, rnd.randint(50, 130)))
    canvas.alpha_composite(sparks.filter(ImageFilter.GaussianBlur(2)))
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(out, quality=95)
    print(f"{out}  ({W}x{H})")
    return out


def main(argv=None) -> int:
    utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("crop")
    c.add_argument("src")
    c.add_argument("dst")
    c.add_argument("--aspect", default="9:16")
    c.add_argument("--focus", default="0.5,0.5", help="x,y as fractions of the image (0-1)")
    w = sub.add_parser("commons")
    w.add_argument("title", help='e.g. "File:Example.jpg"')
    w.add_argument("dst")
    w.add_argument("--contact", required=False, default="", help="your email or URL (required by Wikimedia)")
    w.add_argument("--width", type=int, default=3000, help="download a scaled copy this wide")
    w.add_argument("--dry-run", action="store_true")
    s = sub.add_parser("svg2png")
    s.add_argument("src")
    s.add_argument("dst")
    s.add_argument("--size", type=int, default=1200)
    e = sub.add_parser("emergence")
    e.add_argument("logo", help="PNG with transparency (use svg2png first for SVG)")
    e.add_argument("dst")
    e.add_argument("--aspect", default="9:16")
    e.add_argument("--bg", default="#11141B")
    e.add_argument("--glow", default="#5B8CFF")
    e.add_argument("--scale", type=float, default=0.30, help="logo height as a share of the short side")
    e.add_argument("--soften", type=float, default=0.0, help="blur radius for illustrated films (0.5-1)")
    e.add_argument("--particles", type=int, default=35)
    e.add_argument("--seed", type=int, default=42)
    a = ap.parse_args(argv)

    if a.cmd == "crop":
        fx, fy = (float(x) for x in a.focus.split(","))
        crop(Path(a.src), Path(a.dst), a.aspect, (fx, fy))
    elif a.cmd == "commons":
        if a.dry_run:
            print(f"[plan] query the Commons API for {a.title}, download a {a.width}px copy to {a.dst}, "
                  f"write {a.dst}.credit.txt. User-Agent contact: {a.contact or 'MISSING (--contact)'}")
            return 0
        commons(a.title, Path(a.dst), a.contact, a.width)
    elif a.cmd == "svg2png":
        print(svg_to_png(Path(a.src), Path(a.dst), a.size))
    elif a.cmd == "emergence":
        emergence(Path(a.logo), Path(a.dst), a.aspect, a.bg, a.glow, a.scale, a.soften, a.particles, a.seed)
    return 0


if __name__ == "__main__":
    sys.exit(main())
