#!/usr/bin/env python3
"""Stitch rendered slide images into one contact sheet for visual QA.

Point it at a folder of slide PNG/JPG files (PowerPoint's Export names them
Slide1.PNG, Slide2.PNG ...; LibreOffice or pdftoppm names work too). Files are
ordered by the number in their name, so Slide10 comes after Slide9.

Usage:
  python contact_sheet.py render/ -o sheet.png --cols 3 --width 480

Requires: pip install pillow. Exit codes: 0 written, 1 error.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


def slide_key(p: Path) -> tuple[int, str]:
    nums = re.findall(r"\d+", p.stem)
    return (int(nums[-1]) if nums else 0, p.name.lower())


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("folder", help="folder of slide images")
    ap.add_argument("-o", "--out", required=True, help="output image (.png or .jpg)")
    ap.add_argument("--cols", type=int, default=2, help="columns (default 2)")
    ap.add_argument("--width", type=int, default=640, help="width of each tile in px (default 640)")
    ap.add_argument("--label", action="store_true", help="print the slide number on each tile")
    a = ap.parse_args(argv)
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        print("error: needs Pillow: pip install pillow", file=sys.stderr)
        return 1
    folder = Path(a.folder)
    if not folder.is_dir():
        print(f"error: {folder} is not a folder", file=sys.stderr)
        return 1
    files = sorted((p for p in folder.iterdir() if p.suffix.lower() in {".png", ".jpg", ".jpeg"}),
                   key=slide_key)
    if not files:
        print(f"error: no PNG or JPG files in {folder}", file=sys.stderr)
        return 1
    if a.cols < 1 or a.width < 64:
        print("error: --cols must be >= 1 and --width >= 64", file=sys.stderr)
        return 1
    first = Image.open(files[0])
    tile_h = round(a.width * first.height / first.width)
    rows = (len(files) + a.cols - 1) // a.cols
    gap = 8
    sheet = Image.new("RGB", (a.cols * a.width + (a.cols + 1) * gap,
                              rows * tile_h + (rows + 1) * gap), "#D0D4DA")
    draw = ImageDraw.Draw(sheet)
    for i, p in enumerate(files):
        im = Image.open(p).convert("RGB").resize((a.width, tile_h))
        x = gap + (i % a.cols) * (a.width + gap)
        y = gap + (i // a.cols) * (tile_h + gap)
        sheet.paste(im, (x, y))
        if a.label:
            draw.rectangle([x, y, x + 34, y + 20], fill="#000000")
            draw.text((x + 6, y + 4), str(i + 1), fill="#FFFFFF")
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print(f"wrote {out}: {len(files)} slides, {a.cols} columns")
    return 0


if __name__ == "__main__":
    sys.exit(main())
