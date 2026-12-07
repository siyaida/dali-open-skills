#!/usr/bin/env python3
"""Assemble a film from a JSON manifest: beats -> normalise -> concat -> voice + music -> MP4 + poster.

A beat is either a generated clip or a still (a real app screenshot, a photo) animated with a
gentle ffmpeg camera move, so UI and text stay pixel-sharp. Voice is one continuous narration
(auto-fitted with atempo up to 1.15x) or one file per beat. Music sits under the voice at a
constant level (default) or with sidechain ducking.

  python build_film.py film.json --locale en --dry-run     # plan, timeline, missing files
  python build_film.py film.json --locale en               # render

Manifest keys: aspect, fps, bg, out, poster_at, beats[{id, dur, clip|still, motion, fit}],
voice{mode: continuous|per-beat, file|files, at|offset, volume},
music{file, volume, mode: constant|sidechain, fade_in, fade_out}, locales{<loc>: overrides}.
Paths are relative to the manifest. See examples/lumora-film.json.
"""
from __future__ import annotations

import argparse
import copy
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hf_common import dims_for_aspect, probe_duration, require_ffmpeg, run_ffmpeg, utf8_stdout  # noqa: E402

MOTIONS = ("push-in", "pull-out", "hold", "drift-up", "drift-down")
MAX_TEMPO = 1.15


def load(manifest: Path, locale: str | None) -> dict:
    m = json.loads(manifest.read_text(encoding="utf-8"))
    if locale:
        over = (m.get("locales") or {}).get(locale)
        if over is None:
            sys.exit(f"error: locale {locale!r} not in manifest (have: {', '.join(m.get('locales', {})) or 'none'})")
        over = copy.deepcopy(over)
        beat_over = over.pop("beats", {})
        m.update(over)
        for b in m["beats"]:
            b.update(beat_over.get(b["id"], {}))
    return m


def zoompan(motion: str, n: int, W: int, H: int, fps: int) -> str:
    c = "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
    z = {"push-in": f"z='1+0.08*on/{n}':{c}",
         "pull-out": f"z='1.08-0.08*on/{n}':{c}",
         "hold": f"z='1.02':{c}",
         "drift-up": f"z='1.06':x='iw/2-(iw/zoom/2)':y='(ih-ih/zoom)*(1-on/{n})'",
         "drift-down": f"z='1.06':x='iw/2-(iw/zoom/2)':y='(ih-ih/zoom)*on/{n}'"}[motion]
    # Pre-scale to twice the output so integer rounding inside zoompan does not jitter.
    return (f"scale={2 * W}:{2 * H}:force_original_aspect_ratio=increase:flags=lanczos,crop={2 * W}:{2 * H},"
            f"zoompan={z}:d={n}:s={W}x{H}:fps={fps},setsar=1,format=yuv420p")


def normalise(ff: str, beat: dict, src: Path, dst: Path, W: int, H: int, fps: int, bg: str) -> None:
    dur = float(beat["dur"])
    enc = ["-an", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(fps)]
    if "still" in beat:
        n = int(round(dur * fps))
        vf = zoompan(beat.get("motion", "push-in"), n, W, H, fps)
        run_ffmpeg([ff, "-y", "-loglevel", "error", "-i", str(src), "-vf", vf, "-frames:v", str(n), *enc, str(dst)])
        return
    have = probe_duration(src)
    if beat.get("fit") == "contain":
        geo = (f"scale={W}:{H}:force_original_aspect_ratio=decrease,"
               f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color={bg}")
    else:
        geo = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}"
    vf = f"{geo},fps={fps},setsar=1,format=yuv420p"
    if have < dur:  # hold the last frame instead of cutting short
        vf += f",tpad=stop_mode=clone:stop_duration={dur - have + 0.05:.3f}"
    run_ffmpeg([ff, "-y", "-loglevel", "error", "-i", str(src), "-vf", vf, "-t", f"{dur:.3f}", *enc, str(dst)])


def audio_plan(m: dict, base: Path, starts: dict, total: float, check: bool):
    """Return (inputs, filter parts, notes, problems)."""
    inputs, parts, notes, problems, vo_labels = [], [], [], [], []
    voice, music = m.get("voice") or {}, m.get("music") or {}
    idx = 1  # 0 is the video
    if voice.get("mode", "continuous") == "continuous" and voice.get("file"):
        f = base / voice["file"]
        at = float(voice.get("at", 0.2))
        room = total - at - 0.3
        chain = ""
        if f.exists():
            d = probe_duration(f)
            tempo = d / room if d > room else 1.0
            if tempo > MAX_TEMPO:
                problems.append(f"voice is {d:.1f}s but the film leaves {room:.1f}s (needs {tempo:.2f}x > "
                                f"{MAX_TEMPO}x). Shorten the script or add a beat.")
            elif tempo > 1.0:
                chain = f"atempo={tempo:.4f},"
                notes.append(f"voice {d:.1f}s fitted into {room:.1f}s with atempo {tempo:.3f} (pitch kept)")
            else:
                notes.append(f"voice {d:.1f}s starts at {at:.1f}s, ends at {at + d:.1f}s of {total:.1f}s")
        elif check:
            problems.append(f"missing voice file {voice['file']}")
        inputs.append(f)
        ms = int(at * 1000)
        parts.append(f"[{idx}:a:0]{chain}adelay={ms}|{ms},volume={float(voice.get('volume', 1.0)):.2f}[vo{idx}]")
        vo_labels.append(f"[vo{idx}]")
        idx += 1
    elif voice.get("mode") == "per-beat":
        off = float(voice.get("offset", 0.2))
        for bid, rel in (voice.get("files") or {}).items():
            f = base / rel
            if bid not in starts:
                problems.append(f"voice file for unknown beat {bid}")
                continue
            if not f.exists() and check:
                problems.append(f"missing voice file {rel}")
            inputs.append(f)
            ms = int((starts[bid] + off) * 1000)
            parts.append(f"[{idx}:a:0]adelay={ms}|{ms},volume={float(voice.get('volume', 1.0)):.2f}[vo{idx}]")
            vo_labels.append(f"[vo{idx}]")
            idx += 1
        notes.append(f"{len(vo_labels)} per-beat voice file(s), each {off:.1f}s after its beat starts")
    if len(vo_labels) > 1:
        parts.append(f"{''.join(vo_labels)}amix=inputs={len(vo_labels)}:normalize=0:duration=longest,apad=whole_dur={total:.3f}[voice]")
    elif vo_labels:
        # pad to full length: sidechaincompress stops when its key input ends
        parts.append(f"{vo_labels[0]}apad=whole_dur={total:.3f}[voice]")

    if music.get("file"):
        f = base / music["file"]
        if not f.exists() and check:
            problems.append(f"missing music file {music['file']}")
        inputs.append(("loop", f))
        vol = float(music.get("volume", 0.18))
        fi, fo = float(music.get("fade_in", 1.0)), float(music.get("fade_out", 1.5))
        parts.append(f"[{idx}:a:0]atrim=0:{total:.3f},asetpts=PTS-STARTPTS,volume={vol:.3f},"
                     f"afade=t=in:st=0:d={fi},afade=t=out:st={max(0.0, total - fo):.3f}:d={fo}[bg]")
        if vo_labels and music.get("mode") == "sidechain":
            parts.append("[voice]asplit=2[vmix][vkey]")
            parts.append("[bg][vkey]sidechaincompress=threshold=0.04:ratio=6:attack=15:release=350[bgd]")
            parts.append("[vmix][bgd]amix=inputs=2:normalize=0:duration=longest[mix]")
        elif vo_labels:
            parts.append("[voice][bg]amix=inputs=2:normalize=0:duration=longest[mix]")
        else:
            parts.append("[bg]anull[mix]")
        notes.append(f"music at volume {vol} ({music.get('mode', 'constant')}), fades {fi}s in / {fo}s out")
    elif vo_labels:
        parts.append("[voice]anull[mix]")
    else:
        notes.append("no voice or music: a silent stereo track is added")
        parts.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{total:.3f}[mix]")
    parts.append(f"[mix]apad,atrim=0:{total:.3f}[aout]")
    return inputs, parts, notes, problems


def main(argv=None) -> int:
    utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("manifest")
    ap.add_argument("--locale", default=None)
    ap.add_argument("--out", default=None, help="override the output path")
    ap.add_argument("--dry-run", action="store_true", help="print the plan and missing files only")
    ap.add_argument("--keep-work", action="store_true", help="keep the normalised beats")
    a = ap.parse_args(argv)

    mpath = Path(a.manifest).resolve()
    base = mpath.parent
    m = load(mpath, a.locale)
    W, H = dims_for_aspect(m.get("aspect", "9:16"))
    fps, bg = int(m.get("fps", 30)), m.get("bg", "#000000")
    out = Path(a.out).resolve() if a.out else (base / m.get("out", "out/film.mp4"))

    t, starts, problems = 0.0, {}, []
    print(f"[plan] {W}x{H} @ {fps} fps -> {out}")
    for b in m["beats"]:
        if "clip" not in b and "still" not in b:
            problems.append(f"beat {b['id']}: needs 'clip' or 'still'")
            continue
        if "still" in b and b.get("motion", "push-in") not in MOTIONS:
            problems.append(f"beat {b['id']}: motion must be one of {', '.join(MOTIONS)}")
        src = base / (b.get("clip") or b.get("still"))
        starts[b["id"]] = t
        flag = "" if src.exists() else "   [missing]"
        kind = f"still/{b.get('motion', 'push-in')}" if "still" in b else "clip"
        print(f"[plan]   {t:6.2f}-{t + float(b['dur']):6.2f}s  {b['id']:<12} {kind:<16} {src.relative_to(base) if src.is_relative_to(base) else src}{flag}")
        if not src.exists():
            problems.append(f"missing {src.name} (beat {b['id']})")
        t += float(b["dur"])
    total = t
    inputs, parts, notes, aprob = audio_plan(m, base, starts, total, check=True)
    problems += aprob
    for n in notes:
        print(f"[plan] audio: {n}")
    print(f"[plan] total {total:.2f}s")
    if problems:
        for p in problems:
            print(f"[missing] {p}" if p.startswith("missing") else f"[problem] {p}")
    if a.dry_run:
        return 0
    if problems:
        sys.exit("error: fix the items above, or run with --dry-run to see the plan")

    ff = require_ffmpeg()
    work = Path(tempfile.mkdtemp(prefix="film-"))
    parts_files = []
    for i, b in enumerate(m["beats"]):
        dst = work / f"{i:02d}-{b['id']}.mp4"
        print(f"[1/4] normalising {b['id']}")
        normalise(ff, b, base / (b.get("clip") or b.get("still")), dst, W, H, fps, bg)
        parts_files.append(dst)
    (work / "list.txt").write_text("".join(f"file '{p.as_posix()}'\n" for p in parts_files), encoding="utf-8")
    print("[2/4] concat")
    run_ffmpeg([ff, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(work / "list.txt"),
                "-c", "copy", str(work / "video.mp4")])
    print("[3/4] audio mix + mux")
    cmd = [ff, "-y", "-loglevel", "error", "-i", str(work / "video.mp4")]
    for inp in inputs:
        cmd += ["-stream_loop", "-1", "-i", str(inp[1])] if isinstance(inp, tuple) else ["-i", str(inp)]
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd += ["-filter_complex", ";".join(parts), "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac",
            "-b:a", "192k", "-ar", "48000", "-t", f"{total:.3f}", "-movflags", "+faststart", str(out)]
    run_ffmpeg(cmd)
    poster = out.with_name(out.stem + "-poster.jpg")
    at = float(m.get("poster_at", max(0.0, total - 1.5)))
    print("[4/4] poster")
    run_ffmpeg([ff, "-y", "-loglevel", "error", "-ss", f"{at:.2f}", "-i", str(out), "-frames:v", "1", "-q:v", "2",
                str(poster)])
    if not a.keep_work:
        shutil.rmtree(work, ignore_errors=True)
    probe = shutil.which("ffprobe")
    if probe:
        r = subprocess.run([probe, "-v", "error", "-show_entries", "format=duration,size:stream=codec_name,width,height",
                            "-of", "compact=p=0:nk=1", str(out)], capture_output=True, text=True)
        print("[check] " + " | ".join(r.stdout.split()))
    print(out)
    print(poster)
    return 0


if __name__ == "__main__":
    sys.exit(main())
