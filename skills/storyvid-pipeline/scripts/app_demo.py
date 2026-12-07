#!/usr/bin/env python3
"""STEP 2 (optional) - animate a REAL app screenshot as an in-app demo beat. Free.

Composites a frame from one of your generated clips into the screenshot's hotspot (the
"uploaded photo"), adds a scan line and a results grid, and renders a floating-phone
showcase on the brand background. The UI stays pixel-true: no AI model touches it.

Config: APP_DEMO in shots.py and the screenshot at CONFIG["app_ui"].
Usage:  python assets-gen/app_demo.py
Output: public/clips2/appdemo-<name>.mp4 (use it in STORIES like any clip)
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from storyvid_lib import load_shots, pil_font, project_root, require_ffmpeg  # noqa: E402


def hex_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def frame_from(clip: str, t: float, dst: Path) -> Path | None:
    for d in ("clips2", "clips"):
        src = project_root() / "public" / d / f"{clip}.mp4"
        if src.exists():
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i", str(src),
                            "-frames:v", "1", str(dst)], check=True)
            return dst
    print(f"note: clip '{clip}' not generated yet - skipped")
    return None


def main() -> int:
    argparse.ArgumentParser(description=__doc__,
                            formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    from PIL import Image, ImageDraw, ImageFilter
    require_ffmpeg()
    sh = load_shots()
    cfg, demo = sh.CONFIG, getattr(sh, "APP_DEMO", None)
    if not demo:
        print("APP_DEMO is not configured in shots.py - nothing to do.")
        return 0
    root = project_root()
    W, H = cfg["W"], cfg["H"]
    accent = hex_rgb(cfg["accent"])
    clips2 = root / "public" / "clips2"
    work = root / "out" / "work" / "appdemo"
    clips2.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)

    ui_path = root / cfg.get("app_ui", "public/brand/app-ui.png")
    if not ui_path.exists():
        print(f"missing {ui_path} - add a real screenshot of your app's key screen.")
        return 1
    UI = Image.open(ui_path).convert("RGB")
    UW, UH = UI.size
    cx, cy, r = demo["hotspot"]
    photo = frame_from(demo["photo_clip"], 2.0, work / "photo.jpg")
    if not photo:
        return 1
    concepts = [f for c in demo.get("concept_clips", [])
                if (f := frame_from(c, 2.5, work / f"c-{c}.jpg"))]
    logo_path = root / cfg.get("logo", "public/brand/logo.png")

    def rounded(img, rad):
        m = Image.new("L", img.size, 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, *img.size], rad, fill=255)
        out = img.convert("RGBA")
        out.putalpha(m)
        return out

    def circle_thumb(path, d):
        im = Image.open(path).convert("RGB")
        s = min(im.size)
        im = im.crop(((im.width - s) // 2, (im.height - s) // 2,
                      (im.width + s) // 2, (im.height + s) // 2)).resize((d, d), Image.LANCZOS)
        m = Image.new("L", (d, d), 0)
        ImageDraw.Draw(m).ellipse([0, 0, d, d], fill=255)
        im.putalpha(m)
        return im

    def background():
        bg = hex_rgb(cfg["bg"])
        base = Image.new("RGB", (W, H), bg)
        glow = Image.new("RGB", (W, H), bg)
        ImageDraw.Draw(glow).ellipse([W // 2 - 520, H // 2 - 720, W // 2 + 520, H // 2 + 200],
                                     fill=tuple(min(255, c + 60) for c in accent))
        return Image.blend(base, glow.filter(ImageFilter.GaussianBlur(180)), 0.5)

    def with_photo(ui):
        d = ImageDraw.Draw(ui, "RGBA")
        d.ellipse([cx - r - 2, cy - r - 2, cx + r + 2, cy + r + 2], fill=(10, 10, 16, 255))
        th = circle_thumb(photo, r * 2)
        ui.paste(th, (cx - r, cy - r), th)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=accent + (255,), width=5)
        return ui

    def with_scan(ui):
        with_photo(ui)
        d = ImageDraw.Draw(ui, "RGBA")
        for off, a in [(0, 220), (-14, 90), (14, 90)]:
            d.line([cx - r, cy + off, cx + r, cy + off], fill=(0, 230, 200, a), width=3)
        return ui

    def with_results(ui):
        d = ImageDraw.Draw(ui, "RGBA")
        # opaque panel: a grid taller than the panel lets the old UI bleed through
        d.rectangle([0, int(UH * 0.11), UW, UH], fill=(8, 8, 14, 248))
        hy = int(UH * 0.19)
        # draw the check mark; a check glyph renders as an empty box in many fonts
        d.ellipse([UW // 2 - 168, hy - 18, UW // 2 - 132, hy + 18], fill=accent + (255,))
        d.line([UW // 2 - 160, hy, UW // 2 - 150, hy + 10], fill=(255, 255, 255, 255), width=4)
        d.line([UW // 2 - 150, hy + 10, UW // 2 - 138, hy - 8], fill=(255, 255, 255, 255), width=4)
        d.text((UW // 2 - 110, hy), demo.get("header", "results ready"), font=pil_font(30),
               fill=(235, 230, 255), anchor="lm")
        pad, cols, rows = 24, 2, 3
        top, bot = int(UH * 0.25), int(UH * 0.96)
        gh = (bot - top - pad * (rows - 1)) // rows
        gw = int(gh * 0.8)
        x0 = (UW - (cols * gw + (cols - 1) * pad)) // 2
        for i, cp in enumerate((list(concepts) + [None])[:6]):
            x = x0 + (i % cols) * (gw + pad)
            y = top + (i // cols) * (gh + pad)
            if cp is None:
                d.rounded_rectangle([x, y, x + gw, y + gh], 18, fill=(20, 18, 30, 255),
                                    outline=accent + (160,), width=2)
                if logo_path.exists():
                    lg = Image.open(logo_path).convert("RGBA").resize((86, 86))
                    ui.paste(lg, (x + gw // 2 - 43, y + gh // 2 - 43), lg)
            else:
                th = rounded(Image.open(cp).convert("RGB").resize((gw, gh), Image.LANCZOS), 18)
                ui.paste(th, (x, y), th)
        return ui

    ph = int(H * 0.81)

    def compose(ui_img, dst):
        bg = background().convert("RGBA")
        scale = ph / UH
        pw = int(UW * scale)
        phone = rounded(ui_img.resize((pw, ph), Image.LANCZOS), 46)
        bg.paste(phone, ((W - pw) // 2, int(H * 0.08)), phone)
        if logo_path.exists():
            lg = Image.open(logo_path).convert("RGBA").resize((120, 120))
            bg.paste(lg, (W // 2 - 60, int(H * 0.90)), lg)
        bg.convert("RGB").save(dst, quality=92)
        return dst

    states = [("s0", UI.copy()), ("s1", with_photo(UI.copy())),
              ("s2", with_scan(UI.copy())), ("s3", with_results(UI.copy()))]
    files = [compose(im, work / f"{demo['name']}-{sid}.jpg") for sid, im in states]
    holds, xf = [1.3, 1.6, 1.6, 2.4], 0.35
    inputs: list[str] = []
    for f, hd in zip(files, holds):
        inputs += ["-loop", "1", "-t", str(hd), "-r", "30", "-i", str(f)]
    fc, prev, tcum = [], "0:v", holds[0]
    for i in range(1, len(files)):
        fc.append(f"[{prev}][{i}:v]xfade=transition=fade:duration={xf}:offset={tcum - xf}[x{i}]")
        prev = f"x{i}"
        tcum += holds[i] - xf
    out = clips2 / f"appdemo-{demo['name']}.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error"] + inputs +
                   ["-filter_complex", ";".join(fc), "-map", f"[{prev}]",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", str(out)], check=True)
    print(f"built public/clips2/{out.name} ({tcum:.1f}s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
