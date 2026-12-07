#!/usr/bin/env python3
"""Fail a .pptx that is really a stack of screenshots.

The hard rule: a delivered PPTX must be native, editable shapes and text. This
checker opens the file (it is a zip of XML) and, per slide, measures editable text
and pictures. A slide FAILS when a picture or background image covers at least
80 % of the slide and the slide carries less than 20 characters of editable text -
the signature of "one screenshot per slide" exports (the default PPTX output of
Marp CLI and of Slidev's --format pptx).

It also lists every font the deck references and which ones are embedded; fonts
that are neither embedded nor commonly installed will be substituted on the
recipient's machine.

Usage:
  python check_pptx_editable.py deck.pptx [--json] [--strict-fonts]

Exit codes: 0 editable, 1 usage error, 2 screenshot slides found (or, with
--strict-fonts, unembedded uncommon fonts). Python 3.10+, stdlib only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from xml.etree import ElementTree as ET

NS = {"p": "http://schemas.openxmlformats.org/presentationml/2006/main",
      "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
COMMON_FONTS = {"arial", "calibri", "calibri light", "cambria", "candara", "consolas",
                "constantia", "corbel", "courier new", "georgia", "segoe ui", "tahoma",
                "times new roman", "trebuchet ms", "verdana", "aptos", "aptos display",
                "helvetica", "helvetica neue", "menlo", "sf pro", "symbol", "wingdings"}


def slide_names(z: zipfile.ZipFile) -> list[str]:
    names = [n for n in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
    return sorted(names, key=lambda n: int(re.search(r"(\d+)", n.rsplit("/", 1)[-1]).group(1)))


def check(path: str) -> dict:
    with zipfile.ZipFile(path) as z:
        pres = ET.fromstring(z.read("ppt/presentation.xml"))
        sz = pres.find("p:sldSz", NS)
        sw, shh = int(sz.get("cx")), int(sz.get("cy"))
        area = sw * shh
        embedded = sorted({f.get("typeface") for f in pres.findall(".//p:embeddedFont/p:font", NS)})
        fonts: set[str] = set()
        theme_fonts = {}
        for n in z.namelist():
            if n.startswith("ppt/theme/") and n.endswith(".xml"):
                t = ET.fromstring(z.read(n))
                for kind in ("majorFont", "minorFont"):
                    lat = t.find(f".//a:{kind}/a:latin", NS)
                    if lat is not None:
                        theme_fonts[kind] = lat.get("typeface")
        slides = []
        for i, name in enumerate(slide_names(z), 1):
            root = ET.fromstring(z.read(name))
            text = "".join(t.text or "" for t in root.iter(f"{{{NS['a']}}}t"))
            pics = []
            for pic in root.iter(f"{{{NS['p']}}}pic"):
                ext = pic.find("p:spPr/a:xfrm/a:ext", NS)
                if ext is not None:
                    pics.append(int(ext.get("cx")) * int(ext.get("cy")) / area)
            bg_image = root.find("p:cSld/p:bg//a:blip", NS) is not None
            for tag in ("latin", "cs", "ea"):
                for f in root.iter(f"{{{NS['a']}}}{tag}"):
                    tf = f.get("typeface")
                    if tf and not tf.startswith("+"):
                        fonts.add(tf)
            big = bg_image or any(p >= 0.8 for p in pics)
            status = "FAIL" if big and len(text.strip()) < 20 else (
                "warn" if big else ("warn" if not text.strip() and not pics else "ok"))
            reason = ("picture covers the slide and there is no editable text (screenshot slide)"
                      if status == "FAIL" else
                      "full-bleed image: make sure no text is baked into it" if big else
                      "empty slide" if status == "warn" else "")
            slides.append({"slide": i, "status": status, "text_chars": len(text.strip()),
                           "pictures": len(pics), "largest_picture_pct": round(100 * max(pics, default=0)),
                           "background_image": bg_image, "reason": reason})
    fonts |= {v for v in theme_fonts.values() if v}
    missing = sorted(f for f in fonts if f not in embedded and f.lower() not in COMMON_FONTS)
    return {"file": path, "slides": slides, "fonts": sorted(fonts), "embedded_fonts": embedded,
            "fonts_at_risk": missing,
            "screenshot_slides": [s["slide"] for s in slides if s["status"] == "FAIL"]}


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("pptx")
    ap.add_argument("--json", action="store_true", help="print JSON")
    ap.add_argument("--strict-fonts", action="store_true",
                    help="also fail when uncommon fonts are referenced but not embedded")
    a = ap.parse_args(argv)
    try:
        r = check(a.pptx)
    except (OSError, KeyError, zipfile.BadZipFile, ET.ParseError) as exc:
        print(f"error: cannot read {a.pptx}: {exc}", file=sys.stderr)
        return 1
    if a.json:
        print(json.dumps(r, indent=2))
    else:
        bad = r["screenshot_slides"]
        print(f"# Editability check: {a.pptx}\n")
        print(f"**{'FAIL' if bad else 'PASS'}**: {len(r['slides'])} slides, "
              f"{len(bad)} screenshot slide(s)\n")
        print("| Slide | Status | Editable chars | Pictures | Largest picture | Note |")
        print("|---|---|---|---|---|---|")
        for s in r["slides"]:
            print(f"| {s['slide']} | {s['status']} | {s['text_chars']} | {s['pictures']} | "
                  f"{s['largest_picture_pct']}%{' + bg image' if s['background_image'] else ''} | {s['reason']} |")
        print(f"\nFonts referenced: {', '.join(r['fonts']) or '-'}")
        print(f"Fonts embedded: {', '.join(r['embedded_fonts']) or 'none'}")
        if r["fonts_at_risk"]:
            print(f"Will be substituted where not installed: {', '.join(r['fonts_at_risk'])} "
                  "(embed them with embed_fonts.py, or switch to a common font)")
    fail = bool(r["screenshot_slides"]) or (a.strict_fonts and bool(r["fonts_at_risk"]))
    return 2 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
