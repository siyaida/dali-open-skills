# Blender Brand Film

> A logo and a story idea go in; a 45-60 second, 4K, fully code-generated 3D brand film with an original score comes out.

Short brand films usually mean hand animation or stock motion templates. This skill has Claude write
the whole film as code: a toy-scale Blender desk set, the real logo sculpted from its vector, small
characters, and one timeline file that keeps every key press, pencil stroke and sound effect on the
same frame. It carries the method and the mistakes of two finished films, so the second render is
the right one.

## What you get

| Output | Where |
| --- | --- |
| 4K master and 1080p MP4, graded, mixed, level-checked | `deliver/` |
| The Blender scene, rebuildable from scripts in about a minute | `blend/film.blend`, `scripts/` |
| An original score and bespoke sound effects (ElevenLabs), plus the mix | `audio/` |
| A free low-res preview of the whole film, before anything is paid for | `deliver/preview.mp4` |
| Contact sheets and motion strips for every look-dev round | `renders/qc/` |
| Cost report: GPU spend against your cap, credits used | printed by the scripts |

## Example

> "Make a 3D brand film for Lumora from this SVG. Use the founder story: Sami draws a plan and the
> pillars rise. Cap Runpod at $8 and ElevenLabs at 2,500 credits."

Claude checks the machine, scaffolds a project from `examples/founder-at-the-desk`, traces the
Lumora mark into extruded pieces, renders look-dev contact sheets until the framing is right, makes a
free Eevee preview, generates the score and effects within the credit cap, estimates the farm at
about $3.50 for three RTX 4090 pods, rents them only after you say yes, verifies every frame range,
deletes the pods and hands over `film_4k.mp4` with the tagline "Ideas, built in light." on the end
card.

## Requirements

- Blender 5.x (the films were made on 5.2; 5.3 is current), FFmpeg, Python 3.10+ with
  `playwright` and `Pillow` (`opencv-python` and `numpy` only for PNG logos). Windows, macOS or Linux.
- Optional `ELEVENLABS_API_KEY` for audio. Optional `RUNPOD_API_KEY`, `runpodctl` 3.x and an OpenSSH
  client for the GPU farm. Keys come from the environment or a gitignored `.env`.
- Cost, measured in November 2026: $3-5 of Runpod GPU time per film at the prices of the day. Audio:
  the dry run estimates about 1,500-1,600 ElevenLabs credits for the examples' effects, plus the
  score (billed per minute at your plan's rate). A local render needs no farm (about half an hour
  for 30 s at 1080p on a mid-range GPU).
- Time: a day of iteration for a new story; about an hour of farm wall-clock for the 4K render.

## Install

```
/plugin install brand-and-media@dali-open-skills
```

Or copy `skills/blender-brand-film` to `~/.claude/skills/`.

## How it works

```
logo SVG/PNG -> 01 trace -> film.py (shots, beats, brand) -> 02 HTML screens (Playwright, no clocks)
            -> 03 build scene in Blender -> look-dev stills -> preview.py (free animatic)
            -> 05 ElevenLabs score + effects (capped) -> 07 frame-accurate mix
            -> farm.py on Runpod (capped, verified) or 04 local render
            -> 06 end card -> 08 grade, dissolve, mix, level check -> MP4
```

## Gotchas it already knows

- Blender 5.0 removed `action.fcurves`; keys live in layered-action channelbags, and the bake walks them.
- A centred motion-blur shutter ghosts the first frame after a cut; open the shutter on the frame and hold keys at cuts.
- AgX washes out exact brand colours; switch the view transform to Standard when colour is the point.
- FFmpeg's `noise` and `vignette` filters silently convert to 8-bit; every colour-space step is explicit and the result is compared with a source frame.
- Community-cloud pods often have no public SSH port; the farm defaults to secure cloud.
- Total GPU cost barely depends on the number of pods, so rent as many fast GPUs as are in stock.
- `pkill -f blender` over SSH kills the SSH session itself; use `pkill -x blender`.
- ElevenLabs retires `music_v1` and `eleven_text_to_sound_v2` in early 2027; the scripts use the successors and take overrides.

## Limits

- It does not animate rigged characters or do lip sync. Characters are rigid parts, by design.
- Claude cannot watch or hear the film. It reads contact sheets, motion strips and measured loudness,
  so a human should watch the final cut.
- GPU stock on Runpod changes by the minute; the farm can stall waiting for capacity.
- A figure of a real person needs that person's permission and is only as good as the photo and the
  description you give.
- The Blender-side scripts were adapted to the 5.3 API from code that ran on 5.2; run the free preview
  before any paid render.

## Origin

Distilled from two real production runs (Nov 2026). The examples use the fictional brand Lumora and
its fictional founder Sami.
