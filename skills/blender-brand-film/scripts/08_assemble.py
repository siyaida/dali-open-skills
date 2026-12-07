"""Assemble, grade, mix and export the film with FFmpeg, then verify the levels.

  python scripts/08_assemble.py --source renders/mezz/cg_full.mkv --out deliver/film_4k.mp4
  python scripts/08_assemble.py --source renders/mezz/cg_full.mkv --height 1080 --crf 20 --out deliver/film_1080p.mp4
  python scripts/08_assemble.py --frames renders/frames_4k                      PNG folder (f0000.png ...) instead
  python scripts/08_assemble.py --frames renders/preview --card renders/endcard_preview --height 540 --out deliver/preview.mp4
  add --dry-run to print the FFmpeg command without running it

The 3D part gets a gentle S-curve in 16-bit RGB; the end card is left clean; a 12-frame dissolve joins
them; fine grain hides banding; the first and last half second fade. If audio/mix.wav is missing the
film gets a silent track, so a preview never blocks on audio.
After encoding, three frames of the result are compared with the source: a large difference means a
colour-range or filter mistake, and the script says so instead of letting it ship.
"""
import argparse, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film
from toolpaths import find_ffmpeg, find_ffprobe, need

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda p: p if os.path.isabs(p) else os.path.join(ROOT, p)
DISSOLVE = 12                       # same as 06_endcard.py


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = ap.add_mutually_exclusive_group()
    src.add_argument("--source", help="mezzanine video of the 3D frames (full-range BT.709, from the farm)")
    src.add_argument("--frames", default="renders/frames_4k", help="PNG folder f0000.png ... (default renders/frames_4k)")
    ap.add_argument("--start", type=int, default=0, help="first frame number in --frames (default 0)")
    ap.add_argument("--card", default="renders/endcard_4k", help="end card PNG folder e0000.png ... (06_endcard.py)")
    ap.add_argument("--audio", default="audio/mix.wav", help="mix (07_mix_audio.py); silence if missing")
    ap.add_argument("--out", default="deliver/film.mp4")
    ap.add_argument("--height", type=int, default=2160, help="output height; width is 16:9 (default 2160)")
    ap.add_argument("--crf", default="15", help="x264 quality (15 for the master, 20 for a preview)")
    ap.add_argument("--dry-run", action="store_true", help="print the FFmpeg command and exit")
    a = ap.parse_args()

    ffmpeg = need(find_ffmpeg(), "ffmpeg", "Install FFmpeg (see references/setup.md).")
    height = a.height - a.height % 2
    width = (height * 16 // 9) // 2 * 2
    fps, cg_dur, total = film.FPS, film.CG_END / film.FPS, film.TOTAL / film.FPS
    card, out, audio = P(a.card), P(a.out), P(a.audio)

    if a.source:
        source = P(a.source)
        cg_in = ["-i", source]
        to_rgb = "scale=%d:%d:flags=lanczos:in_range=pc:in_color_matrix=bt709:out_range=pc" % (width, height)
    else:
        source = os.path.join(P(a.frames), "f%04d.png")
        cg_in = ["-framerate", str(fps), "-start_number", str(a.start), "-i", source]
        to_rgb = "scale=%d:%d:flags=lanczos" % (width, height)
    if os.path.exists(audio):
        audio_in = ["-i", audio]
    else:
        print("note: %s not found, using a silent track" % os.path.relpath(audio, ROOT))
        audio_in = ["-f", "lavfi", "-t", "%.3f" % total, "-i", "anullsrc=channel_layout=stereo:sample_rate=48000"]
    # every colour-space change is explicit: filters that only take 8-bit YUV (noise) come after one deliberate conversion
    fc = ("[0:v]%s,format=gbrp16le,curves=master='0/0 0.22/0.205 0.5/0.505 0.78/0.80 1/1',setsar=1,fps=%d[cg];"
          "[1:v]scale=%d:%d:flags=lanczos,format=gbrp16le,setsar=1,fps=%d[card];"
          "[cg][card]xfade=transition=fade:duration=%.4f:offset=%.4f,"
          "scale=out_color_matrix=bt709:out_range=tv,format=yuv444p,"
          "noise=alls=3:allf=t+u,fade=t=in:st=0:d=0.5,fade=t=out:st=%.3f:d=0.5,format=yuv420p[v]"
          % (to_rgb, fps, width, height, fps, DISSOLVE / fps, cg_dur - DISSOLVE / fps, total - 0.5))
    cmd = ([ffmpeg, "-y", "-hide_banner", "-loglevel", "error"] + cg_in +
           ["-framerate", str(fps), "-start_number", "0", "-i", os.path.join(card, "e%04d.png")] + audio_in +
           ["-filter_complex", fc, "-map", "[v]", "-map", "2:a",
            "-c:v", "libx264", "-preset", "slow", "-crf", a.crf, "-profile:v", "high", "-pix_fmt", "yuv420p",
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
            "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart", "-t", "%.3f" % total, out])
    if a.dry_run:
        print(subprocess.list2cmdline(cmd)); return
    if not os.path.exists(os.path.join(card, "e0000.png")):
        sys.exit("no end card in %s: run scripts/06_endcard.py first" % card)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    subprocess.run(cmd, check=True)
    probe = find_ffprobe()
    if probe:
        r = subprocess.run([probe, "-v", "error", "-show_entries", "stream=codec_name,width,height,r_frame_rate,nb_frames,duration",
                            "-of", "compact", out], capture_output=True, text=True)
        print(r.stdout.strip())
    print("wrote", out, "%.1f MB" % (os.path.getsize(out) / 1e6))

    # ---- level check: the same frame from source and result, as small grey images ------------------
    def grab(args, vf):
        p = subprocess.run([ffmpeg, "-v", "error"] + args + ["-frames:v", "1", "-vf", vf + ",scale=320:180,format=gray", "-f", "rawvideo", "-"],
                           capture_output=True)
        return (sum(p.stdout) / len(p.stdout) / 255) if p.stdout else None

    worst = 0.0
    for n in (int(film.CG_END * 0.2), int(film.CG_END * 0.5), int(film.CG_END * 0.8)):
        if a.source:
            x = grab(["-ss", "%.4f" % (n / fps), "-i", source], "scale=in_range=pc:in_color_matrix=bt709:out_range=pc,format=gbrp")
        else:
            x = grab(["-start_number", str(n), "-i", source], "format=gbrp")
        y = grab(["-ss", "%.4f" % (n / fps), "-i", out], "format=gbrp")
        if x is not None and y is not None:
            worst = max(worst, abs(x - y))
            print("level check frame %d: source mean %.3f, result mean %.3f" % (n, x, y))
    print("LEVELS OK" if worst < 0.03 else "LEVELS DIFFER by %.3f: check the filter chain before delivering" % worst)


if __name__ == "__main__":
    main()
