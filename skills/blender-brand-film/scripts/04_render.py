"""Render a frame range of blend/film.blend to a PNG sequence (run with Blender). Resumable and
shareable: existing frames are skipped (no overwrite) and placeholders let several workers split one folder.

  blender -b blend/film.blend --python scripts/04_render.py -- --start 0 --end 1151 \
          [--step 1] [--scale 100] [--samples 96] [--noise 0.02] [--out renders/frames_4k] [--cpu] [--engine EEVEE]

A relative --out is resolved against the project, not Blender's working directory.
"""
import bpy, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import film, render_settings

ROOT = os.path.dirname(HERE)
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = lambda n, d=None: argv[argv.index(n) + 1] if n in argv else d
if "--help" in argv or "-h" in argv:
    print(__doc__); sys.exit(0)

sc = bpy.context.scene
render_settings.apply(sc, samples=int(opt("--samples", 96)), scale=int(opt("--scale", 100)), noise=float(opt("--noise", 0.02)),
                      engine=opt("--engine", "CYCLES"))
dev = 'CPU' if "--cpu" in argv or sc.render.engine != 'CYCLES' else render_settings.use_gpu()
out = opt("--out", os.path.join(ROOT, "renders", "frames_4k"))
out = out if os.path.isabs(out) else os.path.join(ROOT, out)
os.makedirs(out, exist_ok=True)
sc.render.filepath = os.path.join(out, "f")
sc.render.use_overwrite = False
sc.render.use_placeholder = True
sc.frame_start, sc.frame_end, sc.frame_step = int(opt("--start", 0)), int(opt("--end", film.CG_END - 1)), int(opt("--step", 1))
t0 = time.time()
print("RENDER start engine=%s device=%s frames=%d-%d step=%d scale=%s samples=%s -> %s" % (
    sc.render.engine, dev, sc.frame_start, sc.frame_end, sc.frame_step, opt("--scale", 100), opt("--samples", 96), out), flush=True)
bpy.ops.render.render(animation=True)
print("RENDER done %.1fs" % (time.time() - t0), flush=True)
