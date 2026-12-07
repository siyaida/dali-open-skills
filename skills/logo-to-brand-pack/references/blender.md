# Blender notes for the stills and bumper agents

Read this before building the 3D logo or rendering the bumper. It is self-contained; if the separate
`blender-brand-film` skill is installed, its scripts and farm notes are a richer source for the same
patterns.

## Version and invocation

- Any Blender from 4.2 works for these scripts; 5.3 (November 2026) was current on 2026-12-07. Use the same
  version locally and on any rented GPU, or the `.blend` may not open the same way.
- Everything is a script run headless, never a GUI step:
  `blender --background --python scripts/build_logo.py -- --res 1280x720`
  Arguments after `--` are the script's own: `argv = sys.argv[sys.argv.index("--") + 1:]`.
- Find Blender with `scripts/scout_tools.py` (it checks `BLENDER`, `PATH` and the usual install folders).

## GPU in background mode

Preferences are not saved between background runs. Set the device in every script:

```python
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"        # or CUDA, HIP, METAL, ONEAPI: try in that order, catch TypeError
prefs.get_devices()
for d in prefs.devices:
    d.use = d.type != "CPU"
bpy.context.scene.cycles.device = "GPU"
```

Report the device actually used, and which denoiser ran (OptiX or OpenImageDenoise).

## Geometry from the traced SVGs

- The brand agent publishes `01-brand/svg/index.json`: every piece of the logo with its bounding box in
  logo coordinates. Build from those files, never from a font, and never re-typeset a wordmark.
- Blender's bundled Python has no shapely and no SVG path library. Do geometry prep (parse paths, flatten
  curves, resolve holes, offset or snap straight edges) in system Python, write plain JSON polygons, and
  build meshes from that JSON in Blender with `bmesh` (or curve objects with extrude and bevel).
- One object per connected shape, named in reading order, in collections (mark, wordmark, motif), at a
  real-world scale. Keep the gaps between shapes at their measured width so the front silhouette matches
  the flat logo.

## Look

- Two finishes of the brand material (for example polished and brushed metal) so parts read against each
  other. Physically plausible values in the Principled BSDF; no emission tricks to fake contrast.
- A backdrop in the brand's dark or base colour: match the token value, then measure the rendered
  backdrop and report it. Keep that value identical in stills and bumper.
- **Contrast check.** A flat logo that relies on dark-on-light shapes becomes raised polished metal in 3D,
  which reads dark only because it mirrors a dark room. Past about 40° from frontal, or with a bright light
  in the mirrored zone, the shapes merge. Write the safe camera-angle range in `BLENDER-NOTES.md`; the
  bumper stays inside it.

## Stills

- Transparent film (`scene.render.film_transparent = True`), PNG RGBA, 16-bit where it helps.
- Master sizes even when the video is 720p: hero 3000 px, parts 1600 px, wide plate 3840×2160. They render
  in seconds; the print PDF needs them. Run A rendered its whole 720p set in under a minute at 1024 samples
  on a mid-range laptop GPU.
- Motion blur is off in the stills file; the bumper agent switches it on.
- A tangent-space normal map of the mark from the front camera lets the website relight the mark in WebGL.

## Bumper

- Script the animation (`scripts/anim_bumper.py`) with one resolution flag.
- Two animatic rounds at 480p and low samples, each assembled and turned into a 12-frame contact sheet that
  you Read. In run A four problems were caught this way: a blown-out macro sweep, the wordmark starting
  off-frame, a light pulse greying the wall, a glint washing the mark white.
- Final: Cycles at about 128 to 160 samples with denoising, a 16-bit PNG sequence.
- Measured on a mid-range laptop GPU: 1.7 to 2.4 s per frame at 720p (270 frames in under ten minutes),
  4.4 s per frame at 1080p, about 20 s per frame at 4K.

Assembly with ffmpeg:

```bash
ffmpeg -framerate 30 -i frames/%04d.png -i sting.wav -c:v libx264 -pix_fmt yuv420p -crf 16 \
       -c:a aac -b:a 192k -shortest -movflags +faststart <slug>-bumper-720p.mp4
ffmpeg -i <slug>-bumper-720p.mp4 -an -c:v copy <slug>-bumper-720p-silent.mp4
ffmpeg -framerate 30 -i frames/%04d.png -c:v prores_ks -profile:v 4444 -pix_fmt yuva444p10le <slug>-bumper-alpha.mov
ffmpeg -ss <start> -t 5 -i <slug>-bumper-720p-silent.mp4 -c:v libvpx-vp9 -b:v 0 -crf 36 -an <slug>-bumper-loop.webm
```

Read frames from the PNG sequence AND frames decoded back from the MP4: encoding can shift colours.
Compare the end frame with the supplied artwork, in pixels.

## Rendering on rented GPUs (Runpod)

Only when the run settings allow it (`render.cloud` is `auto` or `always`) and `RUNPOD_API_KEY` is set.

1. **Measure first.** Render three representative frames locally (macro, mid, wide) and extrapolate. With
   `auto`, rent only when the local estimate passes `render.localMinutes` (25 by default): booting pods
   takes longer than a short local render.
2. **Pack the file.** `bpy.ops.file.pack_all()` so textures travel inside the `.blend`; save a copy for the
   farm.
3. **Create pods** named `<slug>-bumper-<n>`, RTX 4090 class on secure cloud, at most `render.maxPods`, with
   the same Blender version as local. The CLI is `runpodctl` (3.1.2 on 2026-12-07:
   `runpodctl pod create --image <img> --gpu-id "NVIDIA GeForce RTX 4090" --wait`, `runpodctl pod list`,
   `runpodctl pod delete <id>`, `runpodctl volume list`; files with `runpodctl send` / `runpodctl receive`
   or `runpodctl network-volume upload|download`). Check `runpodctl --help` on your install: versions
   before 2.0 used other verbs (`get pod`, `remove pod`).
4. **One test frame per pod** before splitting the range: `blender -b farm.blend -E CYCLES -o //frames/#### -s 1 -e 1 -a`.
5. **Split the frames** across pods (`-s <start> -e <end> -a`), pull every frame back, and verify the count
   and that none is black or corrupt before deleting anything remote.
6. **Delete every pod you created, then run `runpodctl pod list` and `runpodctl volume list` to prove none
   remain.** Put the listing and the measured cost in `BUMPER-NOTES.md`. Touch no other pod on the account.
7. Hard cap: `render.runpodCapUsd`. If capacity is missing, terminate what you started and finish locally.

Estimated in run A (not measured): a 4K bumper in about 45 minutes and USD 1.50 on two RTX 4090 pods.

## Disk

16-bit PNG frames are large: 1.1 GB of run B's 3.1 GB. Delete animatic frames once the final is verified;
keep the final sequence until the user approves the bumper.
