"""Build the whole film scene from scratch and save blend/film.blend (run with Blender).

  blender -b --factory-startup --python scripts/03_build_scene.py -- [options]

Options (after the --):
  --stills 10,150,...   render these frames to renders/stills/ after building
  --samples N           samples for --stills (default 48)
  --scale P             resolution percentage for --stills (default 25)
  --engine E            CYCLES (default) or EEVEE for --stills
  --only-frames         bake animation only on the still frames (fast look-dev iteration)
  --no-save             do not write the .blend
The story lives in story_build.py (geometry on top of scene_build) and story_anim.py (choreography,
cameras); both read the shared timeline in film.py.
"""
import bpy, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import film, render_settings
import story_build, story_anim
import scene_build as SB

ROOT = os.path.dirname(HERE)
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = lambda name, default=None: argv[argv.index(name) + 1] if name in argv else default
if "--help" in argv or "-h" in argv:
    print(__doc__); sys.exit(0)

stills = [int(x) for x in opt("--stills", "").split(",") if x]
fast = "--only-frames" in argv and stills
t0 = time.time()
for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.lights, bpy.data.cameras, bpy.data.materials, bpy.data.worlds):
    for b in list(coll):
        coll.remove(b)
sc = bpy.context.scene
sc.frame_start, sc.frame_end = 0, film.CG_END - 1
sc.render.fps = film.FPS
C = story_build.build()
n = story_anim.animate(C, frames=stills if fast else None)
render_settings.apply(sc, samples=96, scale=100)

if not fast:        # where the 3D logo sits on screen in the last CG frame -> the 2D end card starts from there
    from bpy_extras.object_utils import world_to_camera_view
    sc.frame_set(film.CG_END - 1)
    cam = bpy.data.objects["Cam_" + film.LAST_CAM]
    bpy.context.view_layer.update()
    xs, ys = [], []
    front = -(SB.LOGO["thick"] - 0.001)
    for p in C["logo"]["pieces"].values():
        o = p["obj"]
        for i, v in enumerate(o.data.vertices):
            if i % 7 == 0 and v.co.y < front:
                c = world_to_camera_view(sc, cam, o.matrix_world @ v.co)
                xs.append(c.x); ys.append(1 - c.y)
    with open(os.path.join(ROOT, "assets", "endcard_match.json"), "w") as f:
        json.dump({"x0": min(xs), "x1": max(xs), "y0": min(ys), "y1": max(ys)}, f)
    sc.frame_set(0)
print("built scene: %d objects, %d keyframes, %.1fs" % (len(bpy.data.objects), n, time.time() - t0), flush=True)

if "--no-save" not in argv:
    os.makedirs(os.path.join(ROOT, "blend"), exist_ok=True)
    path = os.path.join(ROOT, "blend", "film.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, relative_remap=True)
    bpy.ops.file.make_paths_relative()
    try:
        bpy.ops.file.pack_all()          # fonts + stills are packed; image sequences stay next to the project (ui/)
    except Exception as e:
        print("pack note:", e)
    bpy.ops.wm.save_mainfile()
    print("saved", path, flush=True)

if stills:
    render_settings.apply(sc, samples=int(opt("--samples", 48)), scale=int(opt("--scale", 25)), engine=opt("--engine", "CYCLES"))
    if sc.render.engine == 'CYCLES':
        render_settings.use_gpu()
    out = os.path.join(ROOT, "renders", "stills"); os.makedirs(out, exist_ok=True)
    sc.render.use_motion_blur = False
    for f in stills:
        t1 = time.time()
        sc.frame_set(f)
        shot = max((m for m in sc.timeline_markers if m.frame <= f and m.camera), key=lambda m: m.frame)
        sc.camera = shot.camera
        sc.render.filepath = os.path.join(out, "f%04d.png" % f)
        bpy.ops.render.render(write_still=True)
        print("still %d  %.1fs" % (f, time.time() - t1), flush=True)
