#!/usr/bin/env python3
"""STEP 4 - assemble the final film(s) from real clips and audio. Free (ffmpeg only).

Fits each clip to its EDL slot (scale + centre-crop, no letterbox), concatenates, burns the
ASS captions, mixes music DUCKED under the voice-over, and appends a branded end card.

Usage:
  python assets-gen/assemble.py [story] [--locale en] [--dry-run]
Output: out/<Project>-<Story>-<LOC>.mp4
"""
from __future__ import annotations

import argparse
import shlex
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from storyvid_lib import (build_ass, default_caption_font, load_shots, project_root,  # noqa: E402
                          require_ffmpeg, subtitles_filter, utf8_stdout)


def hex_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def build_endcard(cfg: dict, work: Path) -> Path:
    from PIL import Image
    W, H = cfg["W"], cfg["H"]
    card = work / "endcard.png"
    base = Image.new("RGB", (W, H), hex_rgb(cfg["bg"]))
    logo_path = project_root() / cfg.get("logo", "public/brand/logo.png")
    if logo_path.exists():
        logo = Image.open(logo_path).convert("RGBA")
        target = int(min(W, H) * 0.30)
        scale = target / max(logo.size)
        logo = logo.resize((max(1, int(logo.width * scale)), max(1, int(logo.height * scale))),
                           Image.LANCZOS)
        base.paste(logo, ((W - logo.width) // 2, int(H * 0.32) - logo.height // 2), logo)
    else:
        print("note: no logo at", logo_path, "- end card is plain (captions still show)")
    base.save(card)
    return card


def clip_path(name: str) -> Path | None:
    for d in ("clips2", "clips"):
        p = project_root() / "public" / d / f"{name}.mp4"
        if p.exists():
            return p
    p = Path(name)
    return p if p.suffix == ".mp4" and p.exists() else None


def assemble(sh, story_id: str, loc: str, dry_run: bool) -> Path | None:
    cfg = sh.CONFIG
    root = project_root()
    W, H, FPS = cfg["W"], cfg["H"], cfg["FPS"]
    work = root / "out" / "work"
    work.mkdir(parents=True, exist_ok=True)
    story = sh.STORIES[story_id]
    out = root / "out" / f"{cfg['project']}-{story_id.capitalize()}-{loc.upper()}.mp4"
    font = cfg.get("font") or default_caption_font()
    ass = build_ass(story, loc, work / f"{story_id}-{loc}.ass", W, H,
                    cfg.get("accent", "#8b5cf6"), font)

    segs = story["segments"]
    missing = [n for (n, _s, _d) in segs if n not in ("WHITE", "BLACK", "CARD") and not clip_path(n)]
    if missing:
        print(f"[stop] missing clips for {story_id}: {', '.join(sorted(set(missing)))}. "
              "Run t2v_pipeline.py / app_demo.py first, or fix the names in STORIES.")
        return None

    inputs: list[str] = []
    vparts: list[str] = []
    for idx, (name, start, dur) in enumerate(segs):
        if name in ("WHITE", "BLACK"):
            col = name.lower()
            inputs += ["-f", "lavfi", "-t", str(dur), "-i", f"color={col}:s={W}x{H}:r={FPS}"]
            vparts.append(f"[{idx}:v]setsar=1[v{idx}]")
        elif name == "CARD":
            inputs += ["-loop", "1", "-t", str(dur), "-r", str(FPS), "-i", str(build_endcard(cfg, work))]
            vparts.append(f"[{idx}:v]scale={W}:{H},setsar=1,fade=in:0:8[v{idx}]")
        else:
            inputs += ["-ss", str(start), "-t", str(dur), "-i", str(clip_path(name))]
            vparts.append(f"[{idx}:v]scale={W}:{H}:force_original_aspect_ratio=increase,"
                          f"crop={W}:{H},fps={FPS},setsar=1[v{idx}]")
    n = len(segs)
    total = sum(d for (_, _, d) in segs)
    idx = n
    audio = root / "public" / "audio"

    music = story.get("music")
    if music and (audio / music).exists():
        inputs += ["-i", str(audio / music)]
    else:
        if music:
            print(f"note: music {music} not found - using silence")
        inputs += ["-f", "lavfi", "-t", str(total), "-i", "anullsrc=r=44100:cl=stereo"]
    music_idx = idx
    idx += 1
    vo_idx = []
    for f, t in story.get("vo", {}).get(loc, []):
        if (audio / f).exists():
            inputs += ["-i", str(audio / f)]
            vo_idx.append((idx, t))
            idx += 1
        else:
            print(f"note: VO {f} not found - skipped")

    duck = "".join(f"+between(t,{a},{b})" for a, b in story.get("music_duck", []))
    fg = ";".join(vparts) + ";"
    fg += "".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0[vcat];"
    fg += f"[vcat]{subtitles_filter(ass.name, root / 'public' / 'fonts')}[vfin];"
    # :a:0 picks the first audio stream (some MP3s carry cover art or a second stream)
    fg += (f"[{music_idx}:a:0]volume='if(0{duck},0.25,0.85)':eval=frame,"
           f"atrim=0:{total},afade=out:st={max(0.0, total - 1.2)}:d=1.2[mus]")
    labels = "[mus]"
    for k, (i, t) in enumerate(vo_idx):
        ms = int(t * 1000)
        fg += f";[{i}:a:0]adelay={ms}|{ms},volume=1.5[vo{k}]"
        labels += f"[vo{k}]"
    # normalize=0 keeps levels; with the default, every added input lowers the others
    fg += f";{labels}amix=inputs={1 + len(vo_idx)}:normalize=0[afin]"

    cmd = (["ffmpeg", "-y", "-v", "error"] + inputs +
           ["-filter_complex", fg, "-map", "[vfin]", "-map", "[afin]",
            "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", str(total), str(out)])
    if dry_run:
        print(" ".join(shlex.quote(c) for c in cmd))
        return None
    print(f"assembling {out.name} ({total:.1f}s)...", flush=True)
    subprocess.run(cmd, check=True, cwd=ass.parent)
    print(f"OK {out.relative_to(root)}", flush=True)
    return out


def main() -> int:
    utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("story", nargs="?")
    ap.add_argument("--locale", action="append")
    ap.add_argument("--dry-run", action="store_true", help="print the ffmpeg command only")
    args = ap.parse_args()
    require_ffmpeg(need_libass=True)
    sh = load_shots()
    sid = args.story or next(iter(sh.STORIES))
    if sid not in sh.STORIES:
        sys.exit(f"error: unknown story '{sid}'. Known: {', '.join(sh.STORIES)}")
    ok = True
    for loc in args.locale or sh.CONFIG.get("locales", ["en"]):
        ok &= assemble(sh, sid, loc, args.dry_run) is not None or args.dry_run
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
