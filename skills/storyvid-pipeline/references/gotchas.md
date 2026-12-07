# StoryVid - the full gotcha list

Learned on a six-film bilingual (Arabic/English) production run in 2026. "Verified 2026-12"
means re-checked against vendor docs on 2026-12-07; "observed" means seen in production and
worth re-checking on new model versions.

## Method

- **Pilot before you pay.** The ffmpeg animatic catches most timing, structure and caption
  problems for nothing. Iterate `shots.py` against it; generate only when it feels right.
- **One config.** Everything creative lives in `shots.py`. Scripts never hard-code a brand.
- **Look at frames.** After generation, pull a frame from every clip before assembling. It is
  cheaper than finding a bad clip in the final render.
- **Mixed pilot.** `pilot.py --real-clips` swaps in clips as they arrive, so you can review a
  half-generated film without waiting for the rest.

## Generation

- People from text, never from a person photo (verified 2026-12: Seedance 2.x rejects real
  faces in reference images; observed: even AI faces trigger it). Products as references are
  fine. See `seedance.md`.
- Identity across clips: reuse one identity block verbatim; fast cuts hide drift.
- Seedance invents garbled signage and screen text - end every prompt with a no-text clause.
- `generate_audio` defaults to true on Seedance 2.x (verified 2026-12). Send `false`.
- Submit all, then poll; journal task ids so a re-run resumes and never re-bills.
- Character-locked keyframes: the old Higgsfield `bytedance/seedream/v4/edit` slug returned
  404 by mid-2026 (observed). For face-consistent keyframes see the higgsfield-cinema skill.

## Audio

- `apply_text_normalization: "off"` for Arabic; Gulf dialect, no tashkeel (observed).
- Always send `model_id: "music_v2_5"`; the API default is the deprecated `music_v1`
  (verified 2026-12).
- Generate music first; cut the montage to the lift.

## Assembly

- **ASS `Spacing` must be 0** or Arabic ligatures break. Write `.ass` as UTF-8 with BOM.
- `amix ... normalize=0` or levels collapse; `adelay` places VO; `between()` sum = duck mask.
- Homebrew's plain `ffmpeg` has no libass (verified 2026-12); use `ffmpeg-full`.
- Fit clips with `scale=...:force_original_aspect_ratio=increase,crop=W:H`.

## Delivery

- Webhooks and plain "post message" permissions cannot upload files. Upload the MP4s where
  your team can download them, then post the link (`notify_webhook.py --link`).
- Never say a file was delivered when only a message was sent.
- Posting is outward-facing: preview the payload, confirm with the user, then `--send`.

## Safety and consent

- Adult cast only. Never generate a photorealistic minor.
- Only use a real person's likeness or voice with their written consent.
- App screenshots: demo data only.

## Environment

- Windows consoles may not print Arabic; the scripts switch stdout to UTF-8.
- Use forward slashes or `pathlib`; every script works from Windows, macOS and Linux.
- Fonts differ per OS. Pin them with `public/fonts/` + `CONFIG["font"]` when the look matters.
