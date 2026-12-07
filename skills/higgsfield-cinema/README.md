# Higgsfield Cinema

> A script goes in; a character-consistent, narrated, scored brand film comes out, in every aspect ratio, without paying twice for a dropped connection.

AI video tools make beautiful five-second clips. A finished film needs more: the same face in
every scene, a voice that sounds like the audience, sharp logos and UI, music under the
voice, and a budget that does not leak through retries. This skill gives Claude the method
and the scripts: Higgsfield for keyframes and motion, ElevenLabs for voice and music, Pillow
and ffmpeg for everything that must stay crisp.

## What you get

| Output | Notes |
|---|---|
| Portraits, keyframes, clips | from a jobs file, stage by stage, cropped to the film's aspect |
| `.hf-state/` journal + `hf-ledger.jsonl` | every request id and estimate; re-runs resume, never re-bill |
| Voice-over, auditions, music bed, sound effects | ElevenLabs, dry run by default |
| Logo bumpers | intro, outro and brand plate in 9:16, 16:9, 1:1 or 4:5, Arabic-safe type |
| Logo-emergence keyframe | the real vector mark, glow and particles, ready to animate |
| `out/<Film>-<LOCALE>-<aspect>.mp4` + poster | H.264 + AAC, exact duration, per language |

## Example

"Make a 30-second brand film for Lumora with our founder character Sami, in English and
Gulf Arabic, vertical and widescreen."

Claude writes a seven-beat sheet and a dialect voice script without vowel marks, asks for a
spending cap, and plans the jobs (dry run). Stage 1 makes Sami's portrait and a dawn
studio establisher; after you approve them, stage 2 makes two scenes locked to his face, and
stage 3 animates four beats with Kling. The real app screenshot becomes a still push-in, the
outro reads «أفكار تُبنى من الضوء» right to left, and `build_film.py` renders
`out/Lumora-Film-AR-9x16.mp4` and the English cut, each exactly 30.0 s, with the spend reported.

## Requirements

- Python 3.10+ with Pillow; ffmpeg and ffprobe with libass (Windows `Gyan.FFmpeg`, macOS
  `ffmpeg-full`, Linux distro ffmpeg).
- Optional: Playwright Chromium, `rsvg-convert` or Inkscape to rasterise SVG logos.
- Paid keys in the environment or a gitignored `.env`: `HF_API_KEY_ID` + `HF_API_KEY_SECRET`
  (Higgsfield) and `ELEVENLABS_API_KEY`.
- Cost: bumpers, keyframe tools and assembly are free. A 30-second film is roughly six image
  generations, four to six 5-second clips, one or two voice takes and a music track; check your
  console prices and set the cap. Time: an afternoon, most of it reviewing.

## Install

```
/plugin install brand-and-media@dali-open-skills
```

Manual: copy `skills/higgsfield-cinema` to `~/.claude/skills/`.

## How it works

```
script + beat sheet
  -> submit.py batch (dry run -> --run --max-usd)
       stage 1 portraits, establishers -> stage 2 character keyframes -> stage 3 motion
       journal + Idempotency-Key + fresh-connection polling + auto-crop
  -> tts.py (voice auditions, synth, music)     keyframe_tools.py + logo_bumper.py (free)
  -> build_film.py manifest --locale xx -> MP4 + poster per language and aspect
```

## Gotchas it already knows

- Some image models ignore `aspect_ratio` and return squares; outputs are checked and cropped.
- A timeout during submit no longer means a second bill: the same `Idempotency-Key` is resent.
- Sending `language_code: "ar"` and writing vowel marks both push Gulf voices toward formal Arabic.
- Motion models morph type and UI, so logos end on a drawn lockup and screens are still beats.
- Kling 2.5 Turbo has no aspect field: the keyframe's shape decides the clip's.
- Wikimedia returns 403 without an identifying User-Agent with real contact details.
- The ElevenLabs Music API default model is being retired; `music_v2_5` is always sent.
- Higgsfield deletes outputs after about 7 days; the runner downloads them immediately.

All sixteen, each marked verified (2026-12) or observed (2026-04), are in `SKILL.md`.

## Limits

- Model ids beyond the public spec (Kling 2.6 / 3.0 / 4.0, Seedance on Higgsfield, reference
  models) must be copied from the Higgsfield console; the skill does not guess them.
- No prices or voice IDs ship with it: you supply prices, and pick voices by ear.
- It does not lip-sync characters or generate dialogue scenes.
- No photorealistic minors, and no real person's likeness or voice without consent.
- It produces files; publishing is up to you.

## Origin

Distilled from a 2026 production run of brand and story films for a client app, merged with
that run's executable pipeline, re-checked against vendor docs in December 2026. Examples use
the fictional brand Lumora.
