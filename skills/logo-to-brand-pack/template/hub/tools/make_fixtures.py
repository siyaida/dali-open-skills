#!/usr/bin/env python3
"""Fill a pack folder with small stand-in deliverables, so the hub can be built and its gate tested
before (or without) a real run. For testing only: the videos are not playable and the PDFs hold one
line of text per page.

    python make_fixtures.py <pack-root>                  # reads <root>/args.json or <root>/00-source/args.json
    python make_fixtures.py <pack-root> --ffmpeg         # real 2-second clips if ffmpeg is installed
    python make_fixtures.py <pack-root> --dry-run        # list what would be written

It never overwrites a file that exists, and it lists what it wrote in <root>/_work/FIXTURES.txt so the
stand-ins can be deleted later. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import shutil
import struct
import subprocess
import sys
import zlib
from pathlib import Path


def png(w: int, h: int, bg: tuple[int, int, int], fg: tuple[int, int, int], clear: bool = False) -> bytes:
    """A flat PNG with a centred block, written without Pillow. clear=True: transparent background (RGBA)."""
    rows = bytearray()
    for y in range(h):
        rows.append(0)
        inside_y = h * 0.3 <= y < h * 0.7
        for x in range(w):
            on = inside_y and w * 0.3 <= x < w * 0.7
            rows += bytes((*fg, 255) if clear and on else (*bg, 0) if clear else fg if on else bg)

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6 if clear else 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(rows), 9)) + chunk(b"IEND", b""))


def pdf(lines: list[str], w: int = 842, h: int = 595) -> bytes:
    """A minimal valid PDF, one ASCII line per page (A4 landscape in points)."""
    esc = lambda s: s.encode("ascii", "replace").decode().replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    n = len(lines)
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>",
            f"<< /Type /Pages /Kids [{' '.join(f'{4 + 2 * i} 0 R' for i in range(n))}] /Count {n} >>".encode(),
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    for i, text in enumerate(lines):
        content = f"BT /F1 32 Tf 60 {h - 120} Td ({esc(text)}) Tj ET".encode()
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {w} {h}] /Resources << /Font << /F1 3 0 R >> >> "
                    f"/Contents {5 + 2 * i} 0 R >>".encode())
        objs.append(b"<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream")
    out, offsets = bytearray(b"%PDF-1.4\n"), []
    for k, body in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{k} 0 obj\n".encode() + body + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    out += b"".join(f"{o:010d} 00000 n \n".encode() for o in offsets)
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(out)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", type=Path)
    ap.add_argument("--ffmpeg", action="store_true", help="make real short clips with ffmpeg instead of stand-in bytes")
    ap.add_argument("--dry-run", action="store_true")
    ns = ap.parse_args()
    root = ns.root.resolve()
    args_file = next((p for p in (root / "args.json", root / "00-source" / "args.json") if p.exists()), None)
    if not args_file:
        print(f"error: no args.json in {root} or {root / '00-source'}", file=sys.stderr)
        return 2
    a = json.loads(args_file.read_text(encoding="utf-8"))
    lc = a.get("languages") or {}
    langs = [lc.get("primary", "ar"), lc.get("secondary", "en")] + [x for x in lc.get("extra", []) if x]
    slug = a.get("slug") or "brand"
    name = (a.get("company") or {}).get("fileName") or slug.capitalize()
    res = f"{(a.get('video') or {}).get('height', 720)}p"
    ff = shutil.which("ffmpeg") if ns.ffmpeg else None
    if ns.ffmpeg and not ff:
        print("warning: ffmpeg not found; writing stand-in bytes", file=sys.stderr)

    written: list[str] = []

    def write(rel: str, data: bytes | str) -> None:
        p = root / rel
        if p.exists():
            return
        written.append(rel)
        if ns.dry_run:
            return
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))

    def video(rel: str, alpha: bool = False) -> None:
        p = root / rel
        if p.exists():
            return
        if ff and not ns.dry_run:
            p.parent.mkdir(parents=True, exist_ok=True)
            codec = ["-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le"] if alpha else \
                    (["-c:v", "libvpx-vp9", "-b:v", "200k"] if rel.endswith(".webm") else ["-c:v", "libx264", "-pix_fmt", "yuv420p"])
            subprocess.run([ff, "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=30:duration=2", *codec, str(p)], check=True)
            written.append(rel)
        else:
            write(rel, b"FIXTURE: stand-in bytes, not a playable video.\n")

    dark, accent, light = (35, 38, 43), (232, 115, 42), (217, 214, 208)
    write("01-brand/png/logo-full-on-dark-4096.png", png(480, 160, dark, accent, clear=True))
    write("01-brand/png/logo-full-black-4096.png", png(480, 160, (255, 255, 255), (0, 0, 0), clear=True))
    write("01-brand/favicon/favicon-512.png", png(64, 64, dark, accent))
    logo = root / (a.get("logoFile") or "-")
    if logo.suffix.lower() == ".svg" and logo.exists():
        write("01-brand/svg/logo-full.svg", logo.read_bytes())
    write("01-brand/BRAND.md", "# Brand guide (fixture)\n\nStand-in written by make_fixtures.py.\n")

    bumper = f"04-blender/bumper/{slug}-bumper"
    video(f"{bumper}-{res}.mp4")
    video(f"{bumper}-{res}-silent.mp4")
    video(f"{bumper}-loop.mp4")
    video(f"{bumper}-loop.webm")
    video(f"{bumper}-alpha.mov", alpha=True)
    write("04-blender/bumper/poster.png", png(320, 180, dark, accent))
    write("04-blender/bumper/endcard.png", png(320, 180, dark, accent))
    for r in ("mark-hero", "mark-front", "logo-full-3d"):
        write(f"04-blender/renders/{r}.png", png(320, 240, dark, accent))

    images = []
    for i, img in enumerate(("hero-plate", "material-macro", "site-detail")):
        write(f"03-ai-images/full/{img}.png", png(320, 180, dark, light if i % 2 else accent))
        images.append({"id": img, "files": {"full": f"full/{img}.png"}, "aspect": "16:9", "generic_place": False,
                       "alt": {l: f"{img} ({l})" for l in langs}})
    write("03-ai-images/manifest.json", json.dumps({"_note": "fixture", "images": images}, indent=1))

    for l in langs:
        L = l.upper()
        write(f"05-company-profile/{name}-Company-Profile-{L}.pdf", pdf([f"{name} profile {L} page {n}" for n in range(1, 5)]))
        write(f"05-company-profile/print/{name}-Company-Profile-{L}-print-bleed.pdf", pdf([f"{name} print {L} page {n}" for n in range(1, 5)], 859, 612))
        video(f"06-video/web/{slug}-brand-film-{l}.mp4")
        video(f"06-video/web/{slug}-brand-film-{l}.webm")
        video(f"06-video/{name}-Brand-Film-{L}.mp4")
        write(f"06-video/web/{slug}-brand-film-{l}.vtt", f"WEBVTT\n\n00:00:00.000 --> 00:00:02.000\n{name} ({l})\n")
        write(f"06-video/web/{slug}-brand-film-{l}.srt", f"1\n00:00:00,000 --> 00:00:02,000\n{name} ({l})\n")
        write(f"06-video/web/poster-{l}.jpg", png(320, 180, dark, accent))   # PNG bytes; browsers sniff it
        write(f"08-qa/site/home-{l}-1440x900.png", png(360, 225, light, dark))
        page = "" if l == langs[0] else f"{l}/"
        up = "" if l == langs[0] else "../"
        write(f"07-website/{page}index.html",
              f'<!doctype html><html lang="{l}"><head><meta charset="utf-8"><title>{name} ({l})</title></head><body>'
              f'<h1>{name} ({l})</h1><p><a href="{up}downloads/{name}-Company-Profile-{L}.pdf" download>Profile PDF</a></p></body></html>\n')
        write(f"07-website/downloads/{name}-Company-Profile-{L}.pdf", pdf([f"{name} {L}"]))
    write("08-qa/QA-REPORT.md", "# QA report (fixture)\n")
    write("02-copy/copy-deck.md", "# Copy deck (fixture)\n")
    write("OPEN-ITEMS.md", "# Open items (fixture)\n\n1. Stand-in item one.\n2. Stand-in item two.\n")

    if not ns.dry_run and written:
        (root / "_work").mkdir(exist_ok=True)
        with (root / "_work" / "FIXTURES.txt").open("a", encoding="utf-8") as f:
            f.write("\n".join(written) + "\n")
    print(f"{'would write' if ns.dry_run else 'wrote'} {len(written)} stand-in files under {root}"
          + ("" if ns.dry_run else " (listed in _work/FIXTURES.txt)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
