#!/usr/bin/env python3
"""Download (optional) and analyse a style-reference video: metadata, cuts, key frames, contact sheet.

Usage:
  python analyze_reference.py <youtube-url-or-local-file> [--out ref] [--fps 1] [--scene 0.3]

Writes into --out (default ref/):
  reference.mp4      the downloaded video (URL input only; max 1080p, for analysis only)
  analysis.json      duration, fps, size, aspect, detected cut times, average shot length
  frames/f_0001.jpg  one frame every 1/--fps seconds
  contact.jpg        a contact sheet of those frames (read it to write the style brief)

The reference defines STYLE only. Never reuse its footage, music or exact edit in the pack.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path


def run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)


def download(url: str, out: Path) -> Path:
    exe = shutil.which("yt-dlp")
    base = [exe] if exe else [sys.executable, "-m", "yt_dlp"]
    target = out / "reference.%(ext)s"
    cmd = base + ["-f", "bv*[height<=1080]+ba/b", "--merge-output-format", "mp4",
                  "--no-playlist", "-o", str(target), url]
    print("downloading reference with yt-dlp ...", flush=True)
    r = subprocess.run(cmd)
    if r.returncode != 0:
        sys.exit("error: yt-dlp failed. Update it (yt-dlp -U or pip install -U \"yt-dlp[default]\") "
                 "and make sure a JS runtime (deno) is installed for YouTube.")
    mp4 = out / "reference.mp4"
    if not mp4.exists():
        cands = sorted(out.glob("reference.*"))
        if not cands:
            sys.exit("error: download produced no file")
        mp4 = cands[0]
    return mp4


def probe(path: Path) -> dict:
    r = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
             "stream=width,height,r_frame_rate:format=duration", "-of", "json", str(path)])
    if r.returncode != 0:
        sys.exit(f"error: ffprobe failed: {r.stderr[:300]}")
    d = json.loads(r.stdout)
    s = d["streams"][0]
    num, den = (int(x) for x in s["r_frame_rate"].split("/"))
    w, h = int(s["width"]), int(s["height"])
    g = math.gcd(w, h)
    return {"duration_s": round(float(d["format"]["duration"]), 2), "fps": round(num / den, 3),
            "width": w, "height": h, "aspect": f"{w // g}:{h // g}",
            "orientation": "portrait" if h > w else ("square" if h == w else "landscape")}


def cuts(path: Path, threshold: float) -> list[float]:
    r = run(["ffmpeg", "-hide_banner", "-i", str(path), "-vf",
             f"select='gt(scene,{threshold})',showinfo", "-an", "-f", "null", "-"])
    return [round(float(m), 2) for m in re.findall(r"pts_time:([0-9.]+)", r.stderr)]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", help="YouTube (or other yt-dlp supported) URL, or a local video file")
    ap.add_argument("--out", default="ref", help="output folder (default: ref)")
    ap.add_argument("--fps", type=float, default=1.0, help="frames per second to extract (default 1)")
    ap.add_argument("--scene", type=float, default=0.3, help="cut-detection threshold 0-1 (default 0.3)")
    ap.add_argument("--cols", type=int, default=6, help="contact sheet columns")
    args = ap.parse_args()
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            sys.exit(f"error: {tool} not found - run preflight.py for install commands")

    out = Path(args.out).resolve()
    (out / "frames").mkdir(parents=True, exist_ok=True)
    src = Path(args.source)
    video = src.resolve() if src.exists() else download(args.source, out)

    meta = probe(video)
    cut_times = cuts(video, args.scene)
    shots = [b - a for a, b in zip([0.0] + cut_times, cut_times + [meta["duration_s"]])]
    meta.update({"source": args.source if not src.exists() else src.name,
                 "cuts_s": cut_times, "shot_count": len(shots),
                 "avg_shot_s": round(sum(shots) / len(shots), 2) if shots else None})

    for old in (out / "frames").glob("f_*.jpg"):
        old.unlink()
    r = run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-vf",
             f"fps={args.fps},scale=480:-2", str(out / "frames" / "f_%04d.jpg")])
    if r.returncode != 0:
        sys.exit(f"error: frame extraction failed: {r.stderr[:300]}")
    n = len(list((out / "frames").glob("f_*.jpg")))
    rows = max(1, math.ceil(n / args.cols))
    # numbered sequence + tile: works on Windows (ffmpeg there has no -pattern_type glob)
    r = run(["ffmpeg", "-y", "-v", "error", "-i", str(out / "frames" / "f_%04d.jpg"),
             "-vf", f"tile={args.cols}x{rows}:padding=4:margin=4", "-frames:v", "1",
             str(out / "contact.jpg")])
    if r.returncode != 0:
        print(f"warning: contact sheet failed: {r.stderr[:200]}")
    meta["frames"] = n
    (out / "analysis.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(json.dumps(meta, indent=2))
    print(f"\nwrote {out / 'analysis.json'}, {n} frames, contact sheet {out / 'contact.jpg'}")
    print("Next: read contact.jpg and a few frames, then write the style brief "
          "(beats with timestamps, palette, motion vocabulary, type, pacing, hook, CTA).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
