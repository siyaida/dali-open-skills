#!/usr/bin/env python3
"""Put images, or evenly spaced frames of films, on one labelled sheet to look at as a set.

  python contact_sheet.py <image or folder ...> --out sheet.jpg [--cols 4] [--width 2400]
  python contact_sheet.py <film.mp4 ...> --frames 5 --out films-sheet.jpg
      one row per film, N frames sampled evenly (needs ffmpeg and ffprobe on PATH)

Folders are read for .jpg .jpeg .png .webp in name order. Each tile is labelled with its file name
(and the time for film frames). The sheet is at most --width pixels wide.
Looking at one sheet beats opening fifteen files: it shows whether a set reads as one world.
Needs Pillow (pip install pillow). Offline; no API key.
"""
from __future__ import annotations

import argparse
import pathlib
import shutil
import subprocess
import sys
import tempfile

IMG = {".jpg", ".jpeg", ".png", ".webp"}
VID = {".mp4", ".webm", ".mov", ".m4v"}


def need_pil():
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        sys.exit("contact_sheet.py needs Pillow: pip install pillow")
    return Image, ImageDraw, ImageFont


def film_frames(film: pathlib.Path, n: int, tmp: pathlib.Path) -> list[tuple[pathlib.Path, str]]:
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        sys.exit("film frames need ffmpeg and ffprobe on PATH")
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                str(film)], capture_output=True, text=True, check=True).stdout.strip() or 0)
    out = []
    for i in range(n):
        t = dur * (i + 0.5) / n
        f = tmp / f"{film.stem}-{i}.jpg"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(film), "-frames:v", "1",
                        "-q:v", "3", str(f)], check=True)
        out.append((f, f"{film.name} @ {t:.1f}s"))
    return out


def main(argv=None) -> None:
    for stream in (sys.stdout, sys.stderr):   # a non-UTF-8 console must not crash on Arabic text
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+", type=pathlib.Path)
    ap.add_argument("--out", type=pathlib.Path, required=True)
    ap.add_argument("--cols", type=int, default=4)
    ap.add_argument("--width", type=int, default=2400)
    ap.add_argument("--frames", type=int, default=5, help="frames per film (films get one row each)")
    a = ap.parse_args(argv)
    Image, ImageDraw, ImageFont = need_pil()

    tiles: list[tuple[pathlib.Path, str]] = []
    films = []
    for p in a.inputs:
        if p.is_dir():
            tiles += [(f, f.name) for f in sorted(p.iterdir()) if f.suffix.lower() in IMG]
        elif p.suffix.lower() in VID:
            films.append(p)
        elif p.suffix.lower() in IMG and p.exists():
            tiles.append((p, p.name))
        else:
            sys.exit(f"not an image, film or folder: {p}")
    with tempfile.TemporaryDirectory() as td:
        cols = a.cols
        if films:
            cols = a.frames
            for f in films:
                tiles += film_frames(f, a.frames, pathlib.Path(td))
        if not tiles:
            sys.exit("nothing to put on the sheet")
        tw = a.width // cols
        th = round(tw * 9 / 16)
        label_h = 26
        rows = -(-len(tiles) // cols)
        sheet = Image.new("RGB", (tw * cols, rows * (th + label_h)), (18, 18, 18))
        draw = ImageDraw.Draw(sheet)
        try:
            font = ImageFont.truetype("DejaVuSans.ttf", 15)
        except OSError:
            font = ImageFont.load_default()
        for i, (f, label) in enumerate(tiles):
            im = Image.open(f).convert("RGB")
            im.thumbnail((tw - 8, th - 8))
            x, y = (i % cols) * tw, (i // cols) * (th + label_h)
            sheet.paste(im, (x + (tw - im.width) // 2, y + (th - im.height) // 2))
            draw.text((x + 6, y + th + 4), label[:60], fill=(220, 220, 220), font=font)
        a.out.parent.mkdir(parents=True, exist_ok=True)
        sheet.save(a.out, quality=85)
    print(f"{a.out}  ({len(tiles)} tiles, {sheet.width}x{sheet.height})")


if __name__ == "__main__":
    main()
