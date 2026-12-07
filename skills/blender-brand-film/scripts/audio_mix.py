"""Frame-accurate sound mix with FFmpeg (engine; a story's 07_mix_audio.py places the cues).

Every cue is placed by frame number from film.py, so a key click lands on the frame the key bottoms
out and a stone rumbles on its own rise frame. The score is faded, dipped under busy foley passages,
then everything is loudness-normalised (single-pass loudnorm, I=-16 LUFS) and limited at -1.5 dBFS.
You cannot hear the result from here: the script prints the measured loudness and true peak instead.
"""
import argparse, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from toolpaths import find_ffmpeg, ffmpeg_major


class Mix:
    def __init__(self, root, fps, total_frames):
        self.root, self.fps, self.dur = root, fps, total_frames / fps
        self.src = os.path.join(root, "audio", "src")
        self.cues = []                     # (name, frame, gain_db, pan -1..1, trim_seconds or None)

    def cue(self, name, frame, db=0.0, pan=0.0, trim=None):
        self.cues.append((name, int(frame), db, pan, trim))

    def drop(self, names):
        self.cues = [c for c in self.cues if c[0] not in names]

    def run(self, score="score", out="audio/mix.wav", score_db=-7.0, duck=(), late=None, beds=("room", "dawn"), argv=None):
        """duck: [(start_s, end_s, factor)] dips the score; late: (from_s, factor) lowers it under a closing voice line."""
        ap = argparse.ArgumentParser(description="Mix the film's sound against the shared timeline.")
        ap.add_argument("--check", action="store_true", help="print the cue sheet and missing files, run nothing")
        a, _ = ap.parse_known_args(argv)
        names = [score] + sorted({c[0] for c in self.cues})
        missing = [n for n in names if not os.path.exists(os.path.join(self.src, n + ".mp3"))]
        if a.check or missing:
            for n, f, db, pan, trim in sorted(self.cues, key=lambda c: c[1]):
                print("  frame %5d  %6.2fs  %-14s %+5.1f dB  pan %+.2f%s" % (f, f / self.fps, n, db, pan, "  trim %.2fs" % trim if trim else ""))
            print("cues: %d, duration %.2fs, sources: %d" % (len(self.cues), self.dur, len(names)))
            if missing:
                print("missing in audio/src:", ", ".join(missing))
                print("generate them with scripts/05_audio_generate.py (paid, needs a credit cap) or drop the cues")
                if not a.check:
                    sys.exit(1)
            return None
        inputs, filt, labels = ["-i", os.path.join(self.src, score + ".mp3")], [], []
        vol = "".join(",volume='if(between(t,%.2f,%.2f),%.2f,1)':eval=frame" % d for d in duck)
        if late:
            vol += ",volume='if(gt(t,%.2f),%.2f,1)':eval=frame" % late
        filt.append("[0:a]aresample=48000,volume=%.1fdB,afade=t=in:d=1.2,afade=t=out:st=%.2f:d=2.2%s,apad=whole_dur=%.2f,atrim=0:%.2f[m]"
                    % (score_db, self.dur - 2.4, vol, self.dur, self.dur))
        for i, (name, frame, db, pan, trim) in enumerate(self.cues, start=1):
            inputs += ["-i", os.path.join(self.src, name + ".mp3")]
            ms = int(round(frame / self.fps * 1000))
            l, r = min(1.0, 1 - pan), min(1.0, 1 + pan)
            tr = ("atrim=0:%.2f,afade=t=out:st=%.2f:d=0.15," % (trim, max(0, trim - 0.15))) if trim else ""
            bed = "afade=t=in:d=1.5,afade=t=out:st=6.2:d=1.6," if name in beds and not trim else ""
            filt.append("[%d:a]aresample=48000,aformat=channel_layouts=stereo,%s%svolume=%.1fdB,pan=stereo|c0=%.2f*c0|c1=%.2f*c1,adelay=%d|%d[s%d]"
                        % (i, tr, bed, db, l, r, ms, ms, i))
            labels.append("[s%d]" % i)
        filt.append("[m]%samix=inputs=%d:normalize=0:dropout_transition=0,atrim=0:%.2f,"
                    "loudnorm=I=-16:TP=-1.5:LRA=11,alimiter=limit=0.84:level=false,aresample=48000[out]" % ("".join(labels), len(labels) + 1, self.dur))
        out = out if os.path.isabs(out) else os.path.join(self.root, out)
        script = os.path.splitext(out)[0] + "_filter.txt"
        with open(script, "w") as f:
            f.write(";\n".join(filt))
        # FFmpeg 7+ reads a filter graph from a file with -/filter_complex (-filter_complex_script is deprecated
        # there); FFmpeg 6 and older (Ubuntu 24.04's package is 6.1) only know -filter_complex_script
        ff = find_ffmpeg() or sys.exit("ffmpeg not found: install FFmpeg (see references/setup.md)")
        flag = "-filter_complex_script" if 0 < ffmpeg_major(ff) < 7 else "-/filter_complex"
        cmd = [ff, "-y", "-hide_banner", "-loglevel", "error"] + inputs + [flag, script, "-map", "[out]", "-c:a", "pcm_s24le", out]
        subprocess.run(cmd, check=True)
        r = subprocess.run([ff, "-hide_banner", "-i", out, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
        tail = r.stderr[r.stderr.rfind("Summary:"):]
        print("wrote %s  cues: %d  duration: %.2fs" % (out, len(self.cues), self.dur))
        print("\n".join(l.strip() for l in tail.splitlines() if any(k in l for k in ("I:", "LRA:", "Peak:"))))
        print("(single-pass loudnorm lands within about 1.5 LU of -16; report the measured value, not the target)")
        return out
