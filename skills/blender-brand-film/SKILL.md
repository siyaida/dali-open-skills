---
name: blender-brand-film
description: >-
  Makes a 45-60 second, 4K, fully code-generated 3D brand film. Python builds a toy-scale Blender
  desk set with the brand's logo sculpted from its SVG or PNG, small characters act out a short
  story, and one timeline file keeps animation, on-screen text and sound in step. ElevenLabs writes
  an original score and sound effects, Cycles renders on rented Runpod GPUs (or locally), and FFmpeg
  grades, mixes and checks the levels. Use when the user asks to "make a 3D brand film", "create a
  cinematic Blender film from my logo", "a little character builds our logo", "a brand film with
  Blender, Runpod and ElevenLabs", "render a film on Runpod", "put a stylized figure of our founder
  in the film", or wants a short company or product film made entirely from code. Ships two finished
  stories as templates, a free local preview, spending caps on every paid step, and the gotchas of
  two production runs.
license: MIT
compatibility: >-
  Needs Blender 5.x (the films were made on 5.2; 5.3 is current), FFmpeg, Python 3.10+ with
  playwright and Pillow (opencv-python and numpy only for PNG logos). Optional: ELEVENLABS_API_KEY for
  audio; RUNPOD_API_KEY, runpodctl 3.x and an OpenSSH client for the GPU farm. Windows, macOS or Linux.
metadata:
  version: "2.0.0"
  last-verified: "2026-12-07"
---

# Blender Brand Film

Make a short cinematic 3D brand film entirely from code and deliver a finished 4K MP4 with sound.
Nothing is modelled or keyed by hand: Python builds the Blender scene, one timeline file (`film.py`)
drives every moving thing, and a change is a text edit plus a rebuild.

Two films were made with this pipeline. They ship as templates, rebranded to the fictional studio
Lumora:

| Example | Story | Length |
| --- | --- | --- |
| `examples/claude-builds-the-logo/` | A small companion types an idea on a laptop and builds the Lumora logo in stone and lacquer, golden hour to sunrise | 52.5 s |
| `examples/founder-at-the-desk/` | Sami, a fictional founder, draws a plan with a pencil; three pillars rise; the desk lamp cranes the logo onto them | 46.5 s |

## Ask first, in one message

Ask only for what is missing:

1. **The logo.** SVG if it exists (best), otherwise a large PNG. The brand colours, the tagline, and
   font files if they may be used.
2. **The story idea**, or permission to adapt one of the two examples.
3. **Spending caps**: a USD cap for Runpod GPUs and an ElevenLabs credit cap. Nothing paid runs
   without them. Offer the free local preview first.
4. **A real person in the film?** Only with that person's permission, and only from a photo the user
   provides. Otherwise use a fictional figure like Sami.
5. **Delivery**: local files only (default), or a page or post as well.

Keys come from the environment or the project's gitignored `.env`: `ELEVENLABS_API_KEY`,
`RUNPOD_API_KEY`. Never print them, never write them into the project. Model usage for this session
is separate from service costs; say so when you report spend.

## Workflow

Do the phases in order. Do not rent GPUs until phase 7 has passed.

### 0. Check the machine
```
python ${CLAUDE_SKILL_DIR}/scripts/preflight.py          # add --farm before phase 9
```
Installs per OS: `references/setup.md`. Read it when something is missing.

### 1. Scaffold
```
python ${CLAUDE_SKILL_DIR}/scripts/new_project.py --target ~/films/my-film --example founder-at-the-desk
```
Copies the engine and one example story, the sample Lumora logo and a `.gitignore` that keeps `.env`,
renders and audio sources out of git. Replace `assets/logo_src/lumora-mark.svg` with the user's logo.
From here on, run everything from the project folder.

### 2. Trace the logo
```
python scripts/01_trace_logo.py                 # first SVG in assets/logo_src, else the first PNG
```
Look at `renders/qc/logo_trace_preview.png` (and, for a PNG, `logo_trace_compare.png` with its IoU).
Pieces become extruded parts; `data-group` and `data-finish` on SVG paths (or `--finish
GROUP=metal`) choose which pieces share a lacquer, metal or satin material. Decide with the user
whether fine decorations are sculpted or only shown flat on screens and the end card.

### 3. Write the story (three files in `scripts/`)
- `film.py`: shots with frame ranges, `BRAND`, story beats as frame numbers, anything two systems
  must agree on (typed text timing, pencil strokes). Pure standard library.
- `story_build.py`: story geometry on top of the shared set in `scene_build.py`.
- `story_anim.py`: choreography, props and cameras, using `lib_anim.py`.

Read `references/story-recipe.md` when designing the story or a character: the shape of a film that
works, the character recipe, the real-person rules and the camera starting points.

### 4. Deterministic 2D sources
```
python scripts/02_render_ui.py --only 0,200,300     # spot check, then without --only
```
Anything on a screen or a page is an HTML page with **no clocks**, rendered frame by frame with
Playwright from the numbers in `film.py`, then mapped into the scene as an image sequence. That keeps
on-screen text, 3D motion and sound in step.

### 5. Look-dev loop (seconds per iteration)
```
blender -b --factory-startup --python scripts/03_build_scene.py -- --no-save --only-frames --stills 40,130,300,520,740,960 --scale 25 --samples 32
python scripts/contact_sheet.py renders/stills renders/qc/sheet.jpg
```
`--only-frames` bakes only those frames, so a rebuild plus a dozen stills takes about a minute.
**Look at every sheet.** Fix composition, intersections, floating objects, unreadable text, anything
cropped. Expect four or five rounds. (`blender` means the path `scripts/toolpaths.py` prints.)

### 6. Free local preview (no cloud, no paid calls)
```
python scripts/preview.py --dry-run
python scripts/preview.py                           # Eevee, 960x540, every 2nd frame -> deliver/preview.mp4
python scripts/strip.py renders/preview renders/qc/m1.jpg 0 300 6
```
Builds the full scene (`blend/film.blend`), renders a held-frame animatic, makes the end card and
assembles it (silent if there is no mix yet). Read the motion strips; never judge motion from stills.
After editing the story, run it with `--force`.

### 7. Benchmark
Render 4-6 representative frames at full 4K locally
(`blender -b blend/film.blend --python scripts/04_render.py -- --start 520 --end 520 --out renders/bench`)
to measure seconds per frame and check noise. 96 samples with OpenImageDenoise was clean on both films.

### 8. Audio (paid, capped)
```
python scripts/05_audio_generate.py                       # dry run: the plan and the estimate, sends nothing
python scripts/05_audio_generate.py --max-credits 2500    # only after the user gave the cap
python scripts/07_mix_audio.py --check                    # cue sheet, missing files
python scripts/07_mix_audio.py                            # audio/mix.wav
```
One score and each effect; files that exist are skipped, so a re-run never pays twice. Spend is
measured from the account's credit counter after every file, and the run stops at the cap. The mix
places every cue by frame number from `film.py`, normalises loudness and limits the peak. You cannot
hear the result: report the measured loudness and peak, and keep creature or voice-like effects low.

### 9. Render (Runpod farm, paid and capped, or local)
```
python scripts/farm/farm.py gpus                                   # live prices and stock
python scripts/farm/farm.py estimate --count 4
python scripts/farm/farm.py create --count 4 --max-usd 8           # prints the plan; add --yes to rent
python scripts/farm/farm.py start --samples 96
python scripts/farm/farm.py status                                 # frames per pod, spend vs cap
python scripts/farm/farm.py fetch                                  # verify sha + frame count, join to cg_full.mkv
python scripts/farm/farm.py remove --yes                           # deletes only verified pods
```
Show the user the estimate and the burn rate and get a yes before `create --yes`. Total cost is
roughly constant however many pods run, so take as many fast GPUs as stock allows. Read
`references/farm.md` for the price and speed table, the measured runs, and what to do with a slow or
unreachable pod. Always finish by listing pods, checking for network volumes and reporting the spend.

No farm: render locally with `04_render.py` (resumable; several local workers can share one folder),
then assemble with `--frames renders/frames_4k`.

### 10. Assemble and check
```
python scripts/06_endcard.py                         # 2D end card that starts where the 3D logo sits
python scripts/08_assemble.py --source renders/mezz/cg_full.mkv --out deliver/film_4k.mp4
python scripts/08_assemble.py --source renders/mezz/cg_full.mkv --height 1080 --crf 20 --out deliver/film_1080p.mp4
```
`08_assemble.py` ends with a level check (source frames against result frames) and prints
`LEVELS OK` or a warning. Then pull frames out of the finished file into a contact sheet and look at
them, including the frames either side of each segment join. Do not hand over before both pass.

### 11. Deliver
Default: the 4K MP4, a 1080p preview, the `.blend`, scripts, audio and a short README with the real
render time and costs. Publishing a page or posting a link is outward-facing: do it only when the
user asked, confirm the destination first, and read `references/delivery.md`.

## Rules that keep the film good

- One timeline. If two things must coincide, both read the same number from `film.py`.
- Characters stay secondary to the brand: expressive poses, restrained humour, no clutter.
- Physical objects, light and scale carry the film. No holograms, neon or particle filler.
- The logo keeps its real geometry and colours. Trace, compare, then extrude. For exact brand colours
  set `VIEW_TRANSFORM = "Standard"` in `film.py`.
- Every teleport happens on a shot cut; `hold_at_cuts()` plus a shutter that opens on the frame keep
  motion blur from smearing across the cut.
- Never claim something works from a still alone: read the motion strips before paying for frames.

## Reference numbers

4K, Cycles, OptiX, 96 samples + denoise. Prices read on 2026-12-07 (secure cloud, on demand); speeds
measured in November 2026 unless marked.

| GPU | Seconds per frame | Runpod $/hr | Note |
| --- | --- | --- | --- |
| RTX 4090 | 6-11 | 0.89 | best value that was actually in stock |
| RTX 5090 | est. 5-8 | 1.39 | not in stock during the runs |
| L40S | about 12 | 1.09 | use when nothing faster is free |
| RTX A5000 | about 25 | 0.27 | cheapest per hour, slow |
| RTX 4060 (local) | about 35 | free | a useful extra worker for the tail |

Measured in November 2026: film one, 1,152 frames, 67 minutes on up to seven pods, $5.31; film two,
1,008 frames, 63 minutes on three RTX 4090 pods plus the local GPU, $3.02. ElevenLabs then cost
1,000-1,300 credits per film with the older models; today's dry run prints the estimate for the
current ones (40 credits per second of effects, plus the score).

## Files

```
scripts/      engine: scene_build.py (studio set, laptop, logo sculpture, companion), lib_anim.py (bake,
              light clock, actors, cameras), render_settings.py, 01-08 pipeline steps, preview.py,
              preflight.py, new_project.py, toolpaths.py, contact_sheet.py, strip.py,
              elevenlabs_audio.py, audio_mix.py, farm/ (farm.py + pod_*.sh)
examples/     two complete stories (timeline, story geometry, choreography, 2D sources, audio, logo)
references/   setup.md, story-recipe.md, farm.md, gotchas.md, delivery.md
```

Read `references/gotchas.md` before writing Blender, FFmpeg or remote-shell code for this pipeline:
each entry cost real time once, and it lists the Blender 5.x API changes that break older scripts.
