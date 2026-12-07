# Gotchas

Each of these cost time on a real run. Listed by where they bite.

## Blender 5.x Python API (checked against 5.3, Dec 2026)

- **Removed in 5.0: the legacy Action API.** `action.fcurves`, `action.groups` and `action.id_root`
  are gone. F-curves live in `action.layers[].strips[].channelbags[].fcurves`; `all_fcurves()` in
  `lib_anim.py` walks them, and `bpy_extras.anim_utils.action_ensure_channelbag_for_slot()` creates
  one. `keyframe_insert()` still works.
- **Deprecated in 5.0:** `Material.use_nodes` and `World.use_nodes` always return True and setting
  them does nothing; new materials get a node tree. `scene.node_tree` is gone (use
  `scene.compositing_node_group`). `scene_build.node_tree_of()` hides the difference.
- **Image output:** set `image_settings.media_type = 'IMAGE'` before `file_format`, or the format
  assignment can fail. `render_settings.apply()` does it.
- **Eevee's engine id** is `'BLENDER_EEVEE'` in 5.x (`'BLENDER_EEVEE_NEXT'` in 4.2-4.5).
  `render_settings.set_engine()` tries both.
- **Unchanged and safe:** Cycles `denoiser = 'OPENIMAGEDENOISE'` or `'OPTIX'` (the new `'DLSS'` is
  viewport only), `denoising_use_gpu`, adaptive sampling, `compute_device_type` values `CUDA OPTIX
  HIP METAL ONEAPI`, `motion_blur_position = 'START'`, the AgX looks, Principled sockets such as
  `'Coat Weight'`, `'Emission Color'`, and `ImageUser.frame_start / frame_offset`.
- Render passes were renamed in 5.0 (`'Z'` is `'Depth'`), and the background-render log format
  changed: do not parse Blender's log lines for progress, count files instead.

## Blender, any version

- Use `--factory-startup` and build everything through the data API and `bmesh`; avoid `bpy.ops`
  except for save, pack and render.
- `bpy_prop_collection` does not accept slice steps (`verts[::7]` fails). Use `enumerate` and `%`.
- Curves to mesh: link a temporary object, `evaluated_depsgraph_get().update()`, then
  `bpy.data.meshes.new_from_object(obj.evaluated_get(dg))`. Same for applying a Boolean.
- A 2D curve with `fill_mode = 'BOTH'` makes an extruded logo piece with its holes (the counters of
  O, R, A) in one go. That is how `scene_build.build_logo()` turns SVG paths into pieces.
- Image sequences cannot be packed into a .blend. Keep `ui/` next to the project with relative
  paths, and set `image_user.frame_start = 0`, `frame_offset = -1` so the file number equals the
  scene frame.
- Object texture coordinates are in *unscaled* mesh space. A unit sphere scaled to 1 cm still reports
  -1..1, so gradients written in metres do nothing.
- Keyframes: set `preferences.edit.keyframe_new_interpolation_type = 'LINEAR'` and bake per frame.
  `lib_anim.Bake` writes keys only where the value changes, which keeps a 1,000-frame film at about
  18,000 keys and the .blend under 3 MB.
- Motion blur and cuts: characters jump between shots. With a centred shutter the first frame of the
  new shot is half ghost. Use `motion_blur_position = 'START'` and make every key on the frame before
  a cut CONSTANT (`hold_at_cuts()`).
- Angles: interpolating from 137 degrees to -135 degrees spins the long way. Run key lists through
  `unwrap()` and per-frame values through `nearest_turn()`.
- A piece whose mesh origin is on its back face floats when laid flat. Check the origin before
  writing rest positions.
- A point light inside its own emissive bulb mesh lights nothing. Put the lamp outside the bulb.
- A relative `--out` given to Blender resolves against Blender's working directory, not the project.
  `04_render.py` resolves it against the project.
- Curve bevel (`bevel_depth`, `offset`) on a 2D filled curve throws long miter spikes at needle-sharp
  corners (brush-stroke logos). The 2D fill also drops caps on outlines with dozens of small holes.
  For such artwork, triangulate outside Blender (`shapely.constrained_delaunay_triangles`, band by
  band between inward offsets) and build the mesh with `from_pydata`.
- A Bevel modifier on a mesh whose shape keys sink parts of it below a surface explodes (coordinates
  in the hundreds of kilometres). Put the rounding into the base mesh instead.
- `to_track_quat('-Z', 'Y')` is undefined for a camera looking straight down. Build the rotation from
  forward and an up hint that blends from world Z to world Y as the view tilts toward the nadir.

## Look and framing

- A logo's own colours do not survive AgX. For a film whose point is the exact brand colours, set
  `VIEW_TRANSFORM = "Standard"` in `film.py`, keep whites near 0.9, and skip the grade.
- Emissive screens blow out under AgX above about 1.5 strength; logo colours wash to white.
- Real scale matters. The desk set is in metres; a 3 cm character needs macro framing (85-100 mm,
  f/8 or tighter, or everything is blur).
- A top-down final shot mirrors any light near the zenith off glossy surfaces into the lens and
  washes the colours out. Light it from 40-50 degrees on two sides.
- Check every shot for the practical lamp, its mast and arm. They wander into wide and low frames.
- Props left over from an earlier beat (a pencil, an eraser) become bars across the hero shot. Tidy
  them away on a cut.
- A dense lattice in front of a low sun makes a moire-like shadow on small letters. Use a coarse
  lattice on the sunrise side.
- Vertical engraved labels need contrast: brass on pale stone disappears, a dark ink colour reads.
- Vector logos often hide in a brand PDF (a cover, a letterhead). `page.get_drawings()` in PyMuPDF
  returns the paths; look there before tracing a small PNG.

## Remote shells (the pods)

- `pkill -f blender` over SSH kills the SSH command itself, because its own command line contains the
  word. Use `pkill -x blender`.
- A background job started over SSH holds the session open unless stdin, stdout and stderr are all
  redirected. `pod_render.sh` uses `nohup ... > log 2>&1 &`.
- Scripts edited on Windows carry CRLF. `farm.py` runs `sed -i 's/\r$//'` on them on the pod.
- `/usr/bin/time` is not installed on the Runpod PyTorch image.
- In PowerShell, `ssh-keygen -N '""'` sets the passphrase to two quote characters. Use `-N ""` from
  a POSIX shell or `-N ''` in PowerShell, and verify with `ssh-keygen -y -P "" -f key`.

## ElevenLabs (checked Dec 2026)

- Music: `POST /v1/music` with `prompt`, `music_length_ms` (3,000-600,000), `model_id`. The default
  model `music_v1` retires on 2027-01-31; the script sets `music_v2_5`.
- Sound effects: `POST /v1/sound-generation` with `text`, `duration_seconds` (0.5-30),
  `prompt_influence`, `model_id`. `eleven_text_to_sound_v2` retires on 2027-03-01; the script sets
  `eleven_text_to_sound_v3`. About 40 credits per second of requested duration.
- Model ids move. Override them with `ELEVENLABS_MUSIC_MODEL`, `ELEVENLABS_SFX_MODEL`,
  `ELEVENLABS_TTS_MODEL` rather than editing code; the current list is at elevenlabs.io/docs/overview/models.
- Connections occasionally reset mid-run. The generator skips files that exist, so run it again.
- Describe the score with timestamps that match the story beats; it follows them loosely.
- Keep creature or voice-like effects low in the mix. You cannot hear the result: report the measured
  loudness and peak.

## FFmpeg

- **Always compare the finished file with a source frame.** An early export shipped with
  `vignette=mode=backward`, which brightens toward the edges and clipped the highlights. It was only
  caught by looking at frames from the final MP4. `08_assemble.py` now measures this itself.
- The `vignette` and `noise` filters accept only 8-bit formats, so FFmpeg silently inserts colour
  conversions around them. Make every conversion explicit (`in_range`, `in_color_matrix`,
  `out_color_matrix`, `out_range`) and do one deliberate step from 16-bit RGB to YUV.
- An overlay PNG sequence must have one pixel format throughout. Chromium writes an opaque screenshot
  without alpha; one RGB frame among RGBA frames makes FFmpeg rebuild the filter graph and silently
  drop the frames around it. Count the frames of every output by decoding (`ffprobe -count_frames`).
- `-filter_complex_script` is deprecated in FFmpeg 7+; the replacement is `-/filter_complex <file>`.
  `audio_mix.py` picks the right one for the installed version.
- Never use `%` formatting on HTML or CSS templates (percent signs in CSS). Use token replacement.
- The mezzanine is full-range 4:4:4 10-bit H.264 at CRF 5: about 59 dB PSNR against the 16-bit PNG
  and 150-250 KB per 4K frame for this kind of clean, denoised picture. The small size is real.
- `loudnorm` in a single pass lands within about 1.5 LU of the target. Report the measured value.

## Running long jobs from an agent

- A long local render can be stopped when the machine runs low on memory. Frames already written are
  safe (the render is resumable); do not restart it unasked. Send the rest to a pod, or ask.
- Never claim a render works from a still alone: read the motion strips first.
