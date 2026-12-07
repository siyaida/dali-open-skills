#!/usr/bin/env python3
"""STEP 1 - the ffmpeg PILOT animatic. Free: no API calls.

Renders each EDL segment as a labelled placeholder card (beat number, source name, wrapped
prompt, duration) tinted by segment type, concatenates them to the exact timeline, burns in
the real ASS captions, and lays any already-generated voice-over on a silent bed. Use it to
lock timing, caption placement and story structure before spending anything.

Usage:
  python assets-gen/pilot.py [story] [--locale en] [--real-clips]

  --real-clips  use a generated clip where one already exists (mixed pilot), cards elsewhere
Output: out/pilot-<story>-<locale>.mp4 for each locale in CONFIG["locales"].
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import textwrap
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from storyvid_lib import (build_ass, default_caption_font, load_shots, pil_font,  # noqa: E402
                          project_root, require_ffmpeg, subtitles_filter, utf8_stdout)

TINT = {"live": (18, 20, 34), "app": (24, 16, 40), "flash": (240, 240, 245),
        "card": (10, 10, 16), "product": (26, 22, 16)}


def classify(name: str) -> str:
    if name in ("WHITE", "BLACK"):
        return "flash"
    if name == "CARD":
        return "card"
    if name.startswith("appdemo"):
        return "app"
    if name.startswith(("pr-", "concept", "product")):
        return "product"
    return "live"


def hex_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def card(cfg: dict, prompts: dict, idx: int, name: str, dur: float, dst: Path) -> Path:
    from PIL import Image, ImageDraw
    W, H = cfg["W"], cfg["H"]
    k = min(W, H) / 1080
    kind = classify(name)
    img = Image.new("RGB", (W, H), TINT[kind])
    d = ImageDraw.Draw(img)
    accent = hex_rgb(cfg.get("accent", "#8b5cf6"))
    dark = (10, 10, 16)
    fg = dark if kind == "flash" else (245, 245, 250)
    sub = dark if kind == "flash" else (170, 170, 185)
    bar = int(130 * k)
    d.rectangle([0, 0, W, bar], fill=accent)
    d.text((int(60 * k), int(40 * k)), f"BEAT {idx:02d}", font=pil_font(int(56 * k)), fill=fg)
    d.text((W - int(60 * k), int(46 * k)), kind.upper(), font=pil_font(int(40 * k)), fill=dark, anchor="ra")
    d.text((W // 2, int(H * 0.32)), name, font=pil_font(int(96 * k)), fill=fg, anchor="mm")
    desc = prompts.get(name, {"WHITE": "white flash", "BLACK": "black cut",
                              "CARD": "end card - logo + call to action"}.get(name, "(real clip)"))
    y = int(H * 0.40)
    width = 42 if H >= W else 70
    for line in textwrap.wrap(desc, width=width)[:8]:
        d.text((W // 2, y), line, font=pil_font(int(38 * k), bold=False), fill=sub, anchor="mm")
        y += int(52 * k)
    d.text((W // 2, H - int(160 * k)), f"{dur:.1f}s", font=pil_font(int(72 * k)),
           fill=accent if kind != "flash" else (60, 40, 110), anchor="mm")
    img.save(dst, quality=90)
    return dst


def find_clip(root: Path, name: str) -> Path | None:
    for d in ("clips2", "clips"):
        p = root / "public" / d / f"{name}.mp4"
        if p.exists():
            return p
    return None


def build(sh, story_id: str, loc: str, real_clips: bool) -> Path:
    cfg = sh.CONFIG
    root = project_root()
    W, H, FPS = cfg["W"], cfg["H"], cfg["FPS"]
    work = root / "out" / "work" / "pilot"
    work.mkdir(parents=True, exist_ok=True)
    story = sh.STORIES[story_id]
    prompts = {name: prompt for (name, _d, prompt) in sh.T2V_SHOTS}
    segs = story["segments"]
    total = sum(d for (_, _, d) in segs)

    inputs: list[str] = []
    vparts: list[str] = []
    for i, (name, start, dur) in enumerate(segs):
        clip = find_clip(root, name) if real_clips else None
        if clip:
            inputs += ["-ss", str(start), "-t", str(dur), "-i", str(clip)]
            vparts.append(f"[{i}:v]scale={W}:{H}:force_original_aspect_ratio=increase,"
                          f"crop={W}:{H},fps={FPS},setsar=1[v{i}]")
        else:
            c = card(cfg, prompts, i + 1, name, dur, work / f"{story_id}-{i:02d}.jpg")
            inputs += ["-loop", "1", "-t", str(dur), "-r", str(FPS), "-i", str(c)]
            vparts.append(f"[{i}:v]scale={W}:{H},setsar=1[v{i}]")
    n = len(segs)

    font = cfg.get("font") or default_caption_font()
    ass = build_ass(story, loc, work / f"{story_id}-{loc}.ass", W, H,
                    cfg.get("accent", "#8b5cf6"), font, pilot=True)

    audio = root / "public" / "audio"
    vo = [(audio / f, t) for (f, t) in story.get("vo", {}).get(loc, []) if (audio / f).exists()]
    bed = n
    inputs += ["-f", "lavfi", "-t", str(total), "-i", "anullsrc=r=44100:cl=stereo"]
    vo_inputs = []
    for k, (p, t) in enumerate(vo):
        inputs += ["-i", str(p)]
        vo_inputs.append((bed + 1 + k, t))

    fg = ";".join(vparts) + ";"
    fg += "".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0[vc];"
    fg += f"[vc]{subtitles_filter(ass.name, root / 'public' / 'fonts')}[vfin]"
    if vo_inputs:
        amix = f"[{bed}:a]atrim=0:{total}[bed]"
        labels = ["[bed]"]
        for j, (i, t) in enumerate(vo_inputs):
            ms = int(t * 1000)
            amix += f";[{i}:a]adelay={ms}|{ms},volume=1.5[vo{j}]"
            labels.append(f"[vo{j}]")
        amix += f";{''.join(labels)}amix=inputs={1 + len(vo_inputs)}:normalize=0[afin]"
        fg += ";" + amix
        amap = "[afin]"
    else:
        amap = f"{bed}:a"

    out = root / "out" / f"pilot-{story_id}-{loc}.mp4"
    cmd = (["ffmpeg", "-y", "-v", "error"] + inputs +
           ["-filter_complex", fg, "-map", "[vfin]", "-map", amap,
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "160k", "-t", str(total), str(out)])
    subprocess.run(cmd, check=True, cwd=ass.parent)  # cwd = .ass folder: no path escaping
    print(f"PILOT -> {out.relative_to(root)} ({total:.1f}s, {n} segments, "
          f"{len(vo_inputs)} VO lines)", flush=True)
    return out


def main() -> int:
    utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("story", nargs="?", help="story id in STORIES (default: the first)")
    ap.add_argument("--locale", action="append", help="render only this locale (repeatable)")
    ap.add_argument("--real-clips", action="store_true", help="use generated clips where they exist")
    args = ap.parse_args()
    require_ffmpeg(need_libass=True)
    sh = load_shots()
    sid = args.story or next(iter(sh.STORIES))
    if sid not in sh.STORIES:
        sys.exit(f"error: unknown story '{sid}'. Known: {', '.join(sh.STORIES)}")
    for loc in args.locale or sh.CONFIG.get("locales", ["en"]):
        build(sh, sid, loc, args.real_clips)
    print("pilot done - review out/pilot-*.mp4, then iterate shots.py before generating anything.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
