"""Local low-resolution preview of the whole film: no cloud, no paid calls.

Runs, in order, each step whose output is missing (or every step with --force, which you want after
editing the story, since the scene build is otherwise skipped once blend/film.blend exists):
  1. 01_trace_logo.py                 assets/logo_traced.json + .svg
  2. 02_render_ui.py                  the story's screen or page frames (Playwright)
  3. 03_build_scene.py in Blender     full bake, saves blend/film.blend
  4. 04_render.py in Blender          every --step-th frame at --scale percent -> renders/preview
  5. fill the skipped frames with the previous one (a held-frame animatic)
  6. 06_endcard.py --scale 0.5        renders/endcard_preview
  7. 08_assemble.py                   deliver/preview.mp4 (silent if there is no audio/mix.wav yet)

  python scripts/preview.py --dry-run                print the commands only
  python scripts/preview.py                          Eevee, 25 % (960x540), every 2nd frame
  python scripts/preview.py --engine cycles --samples 12 --step 3
Eevee needs a GPU with OpenGL; on a headless machine use --engine cycles (CPU works, slowly).
"""
import argparse, os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import film
from toolpaths import find_blender, find_ffmpeg

ROOT = os.path.dirname(HERE)
A = lambda *p: os.path.join(ROOT, *p)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--engine", default="eevee", choices=["eevee", "cycles"])
    ap.add_argument("--scale", type=int, default=25, help="resolution percent of 3840x2160 (default 25)")
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--step", type=int, default=2, help="render every Nth frame, hold it for the rest (default 2)")
    ap.add_argument("--force", action="store_true", help="re-run every step even if its output exists")
    ap.add_argument("--dry-run", action="store_true", help="print the commands, run nothing")
    a = ap.parse_args()

    blender = find_blender() or "blender"
    py = sys.executable
    out = A("renders", "preview")
    height = film.RES[1] * a.scale // 100
    steps = [
        ("trace", A("assets", "logo_traced.json"), [py, A("scripts", "01_trace_logo.py")]),
        ("ui", A("ui", ".rendered"), [py, A("scripts", "02_render_ui.py")]),
        ("build", A("blend", "film.blend"), [blender, "-b", "--factory-startup", "--python", A("scripts", "03_build_scene.py")]),
        ("render", None, [blender, "-b", A("blend", "film.blend"), "--python", A("scripts", "04_render.py"), "--",
                          "--engine", a.engine.upper(), "--scale", str(a.scale), "--samples", str(a.samples), "--noise", "0.08",
                          "--step", str(a.step), "--out", out]),
        ("endcard", A("renders", "endcard_preview", "e0000.png"), [py, A("scripts", "06_endcard.py"), "--scale", "0.5"]),
        ("assemble", None, [py, A("scripts", "08_assemble.py"), "--frames", out, "--card", A("renders", "endcard_preview"),
                            "--height", str(height), "--crf", "23", "--out", A("deliver", "preview.mp4")]),
    ]
    if a.dry_run:
        for name, _, cmd in steps:
            print("%-9s %s" % (name, subprocess.list2cmdline(cmd)))
        print("blender: %s   ffmpeg: %s" % (find_blender() or "NOT FOUND", find_ffmpeg() or "NOT FOUND"))
        return
    if not find_blender():
        sys.exit("Blender not found: install it or set BLENDER to its path (see references/setup.md)")
    if not find_ffmpeg():
        sys.exit("FFmpeg not found: install it (see references/setup.md)")
    for name, marker, cmd in steps:
        if name == "render" and os.path.isdir(out):
            shutil.rmtree(out)               # 04_render.py never overwrites, so start the preview from an empty folder
        if marker and os.path.exists(marker) and not a.force:
            print("skip %-9s (%s exists)" % (name, os.path.relpath(marker, ROOT)))
            continue
        if name == "ui" and not os.path.exists(A("scripts", "02_render_ui.py")):
            continue
        print("run  %-9s" % name, flush=True)
        subprocess.run(cmd, check=True, cwd=ROOT)
        if name == "ui":
            open(marker, "w").close()        # marker: the 2D sources are rendered (delete it, or --force, after editing them)
        if name == "render":
            fill(out, film.CG_END)
    print("preview: deliver/preview.mp4")


def fill(folder, n):
    """Copy the previous rendered frame into every gap so FFmpeg sees a contiguous sequence."""
    last = None
    for f in range(n):
        p = os.path.join(folder, "f%04d.png" % f)
        if os.path.exists(p) and os.path.getsize(p) > 0:
            last = p
        elif last:
            shutil.copyfile(last, p)


if __name__ == "__main__":
    main()
