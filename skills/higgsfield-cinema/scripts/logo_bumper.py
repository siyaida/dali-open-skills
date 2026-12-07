#!/usr/bin/env python3
"""Clean logo bumpers with no AI: Pillow draws the frames, ffmpeg encodes, libass sets the type.

Kinds
  intro   logo eases in, name fades in under it                 (default 2.5 s)
  outro   small logo, tagline, thin rule, subtitle, URL lockup   (default 3.5 s)
  plate   static brand plate with a slow push-in                 (default 5 s)

Any aspect (--aspect 9:16 | 16:9 | 1:1 | 4:5). Arabic and other right-to-left text is
shaped by libass (fribidi + HarfBuzz), so it needs an ffmpeg with the 'subtitles' filter.
Without libass the script falls back to Pillow for Latin text only.

Example
  python logo_bumper.py outro --out bumpers/outro-ar-9x16.mp4 --logo assets/lumora-mark.png \
      --title "لومورا" --tagline "أفكار تُبنى من الضوء" --url lumora.example --bg "#11141B" --accent "#5B8CFF"
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hf_common import default_font_family, dims_for_aspect, has_libass, require_ffmpeg, utf8_stdout  # noqa: E402

RTL = re.compile(r"[֐-ࣿיִ-﷿ﹰ-﻿]")
DEFAULT_DUR = {"intro": 2.5, "outro": 3.5, "plate": 5.0}


def hex_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def ass_colour(h: str) -> str:
    """#RRGGBB -> the override-tag colour form &HBBGGRR&."""
    r, g, b = hex_rgb(h)
    return f"&H{b:02X}{g:02X}{r:02X}&"


def ease_out(x: float) -> float:
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def ts(t: float) -> str:
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def load_logo(path: str | None, accent: str, size: int):
    from PIL import Image, ImageDraw
    if path:
        p = Path(path)
        if p.suffix.lower() == ".svg":
            from keyframe_tools import svg_to_png
            tmp = Path(tempfile.mkdtemp()) / "logo.png"
            p = svg_to_png(p, tmp, size=1200)
        return Image.open(p).convert("RGBA")
    # Placeholder mark: a ring and a dot in the accent colour. Replace with the real logo.
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = hex_rgb(accent)
    w = max(4, size // 14)
    d.ellipse((w, w, size - w, size - w), outline=(*c, 255), width=w)
    r = size // 7
    d.ellipse((size // 2 - r, size // 2 - r, size // 2 + r, size // 2 + r), fill=(*c, 255))
    return im


def layout(kind: str, W: int, H: int) -> dict:
    portrait = H > W
    base = min(W, H)
    if kind == "intro":
        return {"logo_h": int(base * 0.26), "logo_y": int(H * (0.44 if portrait else 0.42)),
                "title_y": int(H * (0.44 if portrait else 0.42) + base * 0.25),
                "sub_y": int(H * (0.44 if portrait else 0.42) + base * 0.34)}
    if kind == "outro":
        ly = H * (0.33 if portrait else 0.27)
        return {"logo_h": int(base * 0.16), "logo_y": int(ly), "title_y": int(ly + base * 0.15),
                "tag_y": int(H * (0.53 if portrait else 0.55)), "rule_y": int(H * (0.59 if portrait else 0.64)),
                "sub_y": int(H * (0.63 if portrait else 0.71)), "url_y": int(H * (0.69 if portrait else 0.81))}
    return {"logo_h": int(base * 0.30), "logo_y": int(H * 0.42), "title_y": int(H * 0.42 + base * 0.27),
            "sub_y": int(H * 0.42 + base * 0.36)}


def text_events(kind: str, a, L: dict, W: int, H: int, dur: float) -> list[tuple]:
    """(start, end, y, size, colour_hex, bold, text) for every text line."""
    k = min(W, H) / 1080
    ev = []
    if kind in ("intro", "plate"):
        t0 = 1.0 if kind == "intro" else 0.4
        if a.title:
            ev.append((t0, dur, L["title_y"], int(84 * k), a.fg, True, a.title))
        if a.subtitle:
            ev.append((t0 + 0.3, dur, L["sub_y"], int(40 * k), a.accent, False, a.subtitle))
    else:
        if a.title:
            ev.append((0.35, dur, L["title_y"], int(54 * k), a.fg, True, a.title))
        if a.tagline:
            ev.append((0.6, dur, L["tag_y"], int(70 * k), a.fg, True, a.tagline))
        if a.subtitle:
            ev.append((1.1, dur, L["sub_y"], int(38 * k), a.fg, False, a.subtitle))
        if a.url:
            ev.append((1.4, dur, L["url_y"], int(40 * k), a.accent, True, a.url))
    return ev


def write_ass(path: Path, events, W: int, H: int, font: str, kind: str, L: dict, accent: str, dur: float):
    lines = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 0",
             "ScaledBorderAndShadow: yes", "", "[V4+ Styles]",
             "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, "
             "Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
             "Alignment, MarginL, MarginR, MarginV, Encoding",
             # Spacing (14th field) must stay 0 or Arabic letters detach.
             f"Style: T,{font},60,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,40,40,0,1",
             "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    for (t0, t1, y, size, col, bold, text) in events:
        # \pos + \an5 places each line exactly; MarginV is ignored for middle alignment anyway.
        tags = f"{{\\an5\\pos({W // 2},{y})\\fs{size}\\b{1 if bold else 0}\\c{ass_colour(col)}\\fad(350,0)}}"
        lines.append(f"Dialogue: 0,{ts(t0)},{ts(t1)},T,,0,0,0,,{tags}{text}")
    if kind == "outro":
        rw = int(min(W, H) * 0.06)
        draw = f"{{\\an7\\pos({W // 2 - rw // 2},{L['rule_y']})\\c{ass_colour(accent)}\\fad(300,0)\\p1}}m 0 0 l {rw} 0 {rw} 2 0 2{{\\p0}}"
        lines.append(f"Dialogue: 0,{ts(0.9)},{ts(dur)},T,,0,0,0,,{draw}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8-sig")  # BOM: libass reads UTF-8 reliably


def render(a) -> int:
    W, H = (int(x) for x in a.size.split("x")) if a.size else dims_for_aspect(a.aspect)
    dur = a.duration or DEFAULT_DUR[a.kind]
    L = layout(a.kind, W, H)
    events = text_events(a.kind, a, L, W, H, dur)
    libass = has_libass()
    needs_shaping = any(RTL.search(e[6]) for e in events)
    print(f"[plan] {a.kind} {W}x{H} {dur:.2f}s @ {a.fps} fps -> {a.out}")
    for e in events:
        print(f"[plan]   text at {e[0]:.1f}s: {e[6]}")
    print(f"[plan] text engine: {'libass' if libass else 'Pillow (Latin only)'}")
    if a.dry_run:
        return 0
    exe = require_ffmpeg()
    if needs_shaping and not libass:
        sys.exit("error: right-to-left text needs an ffmpeg with libass (see references/08-assembly.md).")
    from PIL import Image, ImageDraw, ImageFilter

    bg = Image.new("RGB", (W, H), hex_rgb(a.bg))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gc, base = hex_rgb(a.accent), min(W, H)
    for i in range(30):
        r = int(base * 0.55 * (1 - i / 30))
        gd.ellipse((W // 2 - r, L["logo_y"] - r, W // 2 + r, L["logo_y"] + r), fill=(*gc, int(36 * i / 30)))
    bg = Image.alpha_composite(bg.convert("RGBA"), glow.filter(ImageFilter.GaussianBlur(base // 10))).convert("RGB")
    logo = load_logo(a.logo, a.accent, L["logo_h"])
    logo = logo.resize((int(L["logo_h"] * logo.width / logo.height), L["logo_h"]), Image.LANCZOS)

    tmp = Path(tempfile.mkdtemp(prefix="bumper-"))
    out = Path(a.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    vf = "format=yuv420p"
    if libass and events:
        write_ass(tmp / "bumper.ass", events, W, H, a.font or default_font_family(), a.kind, L, a.accent, dur)
        vf = "subtitles=bumper.ass" + (f":fontsdir={Path(a.fonts_dir).resolve().as_posix().replace(':', chr(92) + ':')}"
                                       if a.fonts_dir else "") + ",format=yuv420p"
    cmd = [exe, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(a.fps), "-i", "-", "-vf", vf, "-c:v", "libx264", "-preset", "medium", "-crf", "17",
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, cwd=str(tmp))  # cwd: no path escaping for the .ass
    n = int(round(dur * a.fps))
    pil_font = None
    for i in range(n):
        t = i / a.fps
        if a.kind == "intro":
            p = ease_out((t - 0.15) / 0.9)
            scale, alpha = 0.9 + 0.1 * p, p
            if t > dur - 0.3:
                alpha *= max(0.0, (dur - t) / 0.3)
        elif a.kind == "outro":
            scale, alpha = 1.0, ease_out((t - 0.05) / 0.5)
        else:
            scale, alpha = 1.0 + 0.04 * (t / dur), ease_out(t / 0.4)
        frame = bg.copy()
        if alpha > 0:
            lw, lh = max(1, int(logo.width * scale)), max(1, int(logo.height * scale))
            lg = logo.resize((lw, lh), Image.BILINEAR)
            if alpha < 1:
                lg.putalpha(lg.getchannel("A").point(lambda v, al=alpha: int(v * al)))
            frame.paste(lg, (W // 2 - lw // 2, L["logo_y"] - lh // 2), lg)
        if not libass and events:  # Latin-only fallback
            from PIL import ImageFont
            d = ImageDraw.Draw(frame)
            for (t0, _t1, y, size, col, _b, text) in events:
                if t >= t0:
                    try:
                        pil_font = ImageFont.load_default(size=size)
                    except TypeError:
                        pil_font = ImageFont.load_default()
                    k = ease_out((t - t0) / 0.35)
                    c = tuple(int(bc + (fc - bc) * k) for bc, fc in zip(hex_rgb(a.bg), hex_rgb(col)))
                    d.text((W // 2, y), text, fill=c, font=pil_font, anchor="mm")
        proc.stdin.write(frame.tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        sys.exit("error: ffmpeg failed while encoding the bumper")
    print(out)
    return 0


def main(argv=None) -> int:
    utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", choices=sorted(DEFAULT_DUR))
    ap.add_argument("--out", required=True)
    ap.add_argument("--aspect", default="9:16")
    ap.add_argument("--size", default=None, help="explicit WxH, overrides --aspect")
    ap.add_argument("--duration", type=float, default=None)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--logo", default=None, help="PNG with transparency, or SVG (needs a rasteriser)")
    ap.add_argument("--title", default="", help="brand name")
    ap.add_argument("--subtitle", default="")
    ap.add_argument("--tagline", default="", help="outro baseline")
    ap.add_argument("--url", default="")
    ap.add_argument("--bg", default="#11141B")
    ap.add_argument("--fg", default="#F6F4EF")
    ap.add_argument("--accent", default="#5B8CFF")
    ap.add_argument("--font", default=None, help="font family name for libass (e.g. 'IBM Plex Sans Arabic')")
    ap.add_argument("--fonts-dir", default=None, help="folder of .ttf/.otf files libass should load")
    ap.add_argument("--dry-run", action="store_true", help="print the plan only")
    return render(ap.parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
