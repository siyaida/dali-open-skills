---
name: higgsfield-cinema
description: >-
  Produces cinematic 30-120 second AI brand and story films on the Higgsfield API, with
  character-consistent portraits, image-to-video motion (Kling and other Higgsfield models),
  ElevenLabs voice-over with natural Arabic dialect or English, an ElevenLabs music bed, clean
  Pillow and ffmpeg logo bumpers, real app screenshots as sharp still beats, and one-command
  ffmpeg assembly in 9:16, 16:9 or 1:1. Ships a checkpointed Higgsfield batch runner with a
  spending cap, idempotent retries and resume, plus sixteen production gotchas marked as
  verified or observed. Use when the user says "make a film with Higgsfield", "cinematic AI
  video from a script", "brand film with Kling", "character-consistent short film", "Arabic
  Saudi or Gulf voice-over for a video", "add background music to an AI video", "16:9 version
  of the film", "illustrated brand film", "use a real photo or our logo as a keyframe", or
  "assemble these clips with voice and music".
license: MIT
compatibility: >-
  Python 3.10+ (scripts use the standard library plus Pillow), ffmpeg/ffprobe with libass for
  bumpers and assembly, optional Playwright Chromium or rsvg-convert for SVG logos. Paid keys:
  HF_API_KEY_ID + HF_API_KEY_SECRET (Higgsfield) and ELEVENLABS_API_KEY. Windows, macOS, Linux.
metadata:
  version: "2.0.0"
  last-verified: "2026-12-07"
---

# Higgsfield Cinema

Make short cinematic films from a script: portraits that keep a face constant, generated
keyframes animated on Higgsfield, ElevenLabs narration in a real dialect, a music bed, and
crisp brand bumpers, assembled by ffmpeg into every aspect you need. Paid steps run through
scripts that plan first, cap spend, journal every request and resume instead of re-billing.

The worked example is a 30-second film for **Lumora**, a fictional AI product studio
(`lumora.example`), with its fictional founder Sami (`examples/lumora-story.md`).

## Pipeline

```
script (dialect VO, no tashkeel) -> beat sheet (5 s / 10 s beats)
  -> portraits (Soul, film aspect)          ┐ stage 1   submit.py batch
  -> establishers (Soul) / real photos      ┘
  -> character keyframes (reference model)    stage 2   (crop to aspect: automatic)
  -> motion (Kling image-to-video)            stage 3
  -> logo emergence keyframe + bumpers        free      keyframe_tools.py, logo_bumper.py
  -> voice-over, music                        paid      tts.py
  -> assembly: beats + still UI beats + VO + bed -> MP4 + poster   build_film.py
```

Scripts live in `${CLAUDE_SKILL_DIR}/scripts/`:

| Script | Does | Paid |
|---|---|---|
| `submit.py` | Higgsfield batch jobs: plan, cap, submit, poll, download, crop, resume; also `estimate`, `probe`, `upload`, `status`, `cancel`, `spec` | yes |
| `tts.py` | ElevenLabs voices search, synth, audition, music, sfx | yes |
| `keyframe_tools.py` | crop to aspect, Wikimedia Commons fetch + credit, SVG to PNG, logo-emergence keyframe | no |
| `logo_bumper.py` | intro / outro / plate bumpers, any aspect, Arabic-safe type via libass | no |
| `build_film.py` | manifest -> normalised beats -> voice + music -> MP4 + poster, per locale | no |

## Workflow

### 0. Set up and agree the budget

- Make a project folder; copy `examples/lumora-jobs.json` and `examples/lumora-film.json`
  in as templates. Create `.env` there with `HF_API_KEY_ID`, `HF_API_KEY_SECRET`,
  `ELEVENLABS_API_KEY`, and a `.gitignore` with `.env`, `.hf-state/`, `out/`. If keys are
  missing, ask the user to add them; never ask for keys in chat and never print them.
- Check tools: `ffmpeg -filters | grep subtitles` (libass), `python -c "import PIL"`.
  Install routes: `references/08-assembly.md`.
- **Ask the user for a spending cap** for visuals and for audio before anything paid.
- Confirm current model ids: `python ${CLAUDE_SKILL_DIR}/scripts/submit.py spec` and the
  console (`references/02-models.md`). Fill `pricing_usd` from the console prices.

### 1. Script and beat sheet

- 30 s = intro bumper + five or six 5 s beats + outro; longer films use 10 s beats. Kling
  takes 5 or 10 s only; Hailuo 6 or 10.
- Cast adults only; check consent for any real likeness (`references/06-safety-and-consent.md`).
- Write the VO in the dialect you want to hear, without tashkeel; about 2.5 words per
  second (`references/05-voice-and-dialect.md`).
- Plan which beats are real assets: app screenshots become still beats, real places come from
  licensed photos, the logo comes from the vector (`references/09-keyframes-photos-and-logos.md`).
- Write one identity block per character and one LOOK token; split each scene into a
  keyframe prompt and a motion prompt (`references/04-characters-and-prompts.md`,
  `references/10-motion-library.md`).

### 2. Keyframes (stages 1 and 2)

```
python ${CLAUDE_SKILL_DIR}/scripts/submit.py batch lumora-jobs.json                      # plan, free
python ${CLAUDE_SKILL_DIR}/scripts/submit.py batch lumora-jobs.json --stage 1 --run --max-usd N
python ${CLAUDE_SKILL_DIR}/scripts/submit.py batch lumora-jobs.json --stage 2 --run --max-usd N
```

**Show the user the portraits and keyframes** (faces, hands, aspect, no stray text) before
paying for motion. Regenerate a weak one with `--reset <id>`.

### 3. Motion (stage 3)

```
python ${CLAUDE_SKILL_DIR}/scripts/keyframe_tools.py emergence <logo.png> keyframes/logo-emergence-9x16.jpg --aspect 9:16
python ${CLAUDE_SKILL_DIR}/scripts/submit.py batch lumora-jobs.json --stage 3 --run --max-usd N
```

If a run stops (timeout, crash), run the same command again: it resumes, it does not resubmit.

### 4. Voice and music

```
python ${CLAUDE_SKILL_DIR}/scripts/tts.py voices --language ar --accent saudi
python ${CLAUDE_SKILL_DIR}/scripts/tts.py audition --voices ID1,ID2 --text-file vo-ar.txt --run --max-usd 1 --usd-per-1k-chars P
python ${CLAUDE_SKILL_DIR}/scripts/tts.py synth --voice ID --text-file vo-ar.txt --out audio/vo-ar.mp3 --run --max-usd 1 --usd-per-1k-chars P
python ${CLAUDE_SKILL_DIR}/scripts/tts.py music --prompt "..." --seconds 30 --out audio/bed.mp3 --run --max-usd 1 --price-usd P
```

Let the user pick the voice by ear. A client-supplied narration file replaces `synth`.

### 5. Bumpers (free)

```
python ${CLAUDE_SKILL_DIR}/scripts/logo_bumper.py intro --out bumpers/intro-9x16.mp4 --logo <logo.png|svg> --title "Lumora"
python ${CLAUDE_SKILL_DIR}/scripts/logo_bumper.py outro --out bumpers/outro-ar-9x16.mp4 --logo <logo> --title "لومورا" --tagline "أفكار تُبنى من الضوء" --url lumora.example
```

Pass the brand colours (`--bg --fg --accent`) and font (`--font`, `--fonts-dir`).

### 6. Assemble, check, deliver

```
python ${CLAUDE_SKILL_DIR}/scripts/build_film.py lumora-film.json --locale en --dry-run
python ${CLAUDE_SKILL_DIR}/scripts/build_film.py lumora-film.json --locale en
python ${CLAUDE_SKILL_DIR}/scripts/build_film.py lumora-film.json --locale ar
```

Watch each film with sound. Check: duration, the voice lands on its beats, the bed sits
under the voice, Arabic shaped and right to left, no warped text, credits for any CC photo.
Report the spend (`hf-ledger.jsonl`, `out/spend-ledger.jsonl`, and the console balance).
Delivery (upload, posting) happens only after the user approves the final cut.

## Rules

- Dry run first, every time. Paid calls need `--run` and a cap the user agreed; unknown
  prices need `--confirm-unknown-cost` (and `--max-jobs`).
- No photorealistic minors. No real person's likeness or voice without written consent. No
  real brand assets other than the client's own.
- Never send UI, screenshots or readable type through a video model; still beats and
  bumpers keep them sharp.
- Never invent model ids, voice ids, prices or licences. Check, or leave a `PASTE_`
  placeholder (the scripts refuse to run placeholders).
- Keys only from the environment or `.env`; never echoed, never committed.

## Sixteen gotchas (each cost real credits)

Marks: **verified 2026-12** = re-checked against vendor docs or the live spec on 2026-12-07;
**observed 2026-04, re-check** = seen in production, not re-tested.

1. **Some image models ignore `aspect_ratio`.** Seedream v4 text-to-image returned 2048x2048
   whatever was asked; DoP Turbo returned squares. Check every output's size; `submit.py`
   crops to the jobs file's `aspect` automatically. *Observed 2026-04, re-check.*
2. **Some models accept unknown fields and bill anyway.** DoP ran with garbage fields. Probe
   with `submit.py probe` (estimate endpoint, nothing generated) before a batch. Failed and
   `nsfw` requests are not charged and queued cancels are refunded per the billing docs.
   *Billing verified 2026-12; DoP behaviour observed 2026-04, re-check.*
3. **Reference images go in a list.** Seedream v4 Edit wanted `image_urls: [...]` (one
   portrait solo, two for a two-shot), not `image_url`. Check the field on your reference
   model's console page. *Observed 2026-04, re-check.*
4. **Durations are enums.** Kling 2.5 Turbo: `5` or `10`; Hailuo 2.3: `6` or `10`. Plan beats
   to them; `build_film.py` trims or holds the last frame. *Verified 2026-12 (spec).*
5. **`language_code: "ar"` flattens dialect accents** toward formal Arabic. Leave it out.
   *Observed 2026-04 on v3, re-check on eleven_v4.*
6. **Tashkeel forces a classical reading.** Strip vowel marks from the VO script; keep them
   only in on-screen brand lines. *Observed 2026-04, re-check.*
7. **Photorealistic minors are rejected as `nsfw`, and must not be generated anyway.**
   Cast adults; swap child roles for adult relatives. `nsfw` is a terminal status.
   *Status verified 2026-12; filter behaviour observed 2026-04.*
8. **Long polls drop and naive retries pay twice.** Fresh connection per poll, a journal of
   request ids, and a deterministic `Idempotency-Key`. *Idempotency verified 2026-12;
   connection resets observed 2026-04.*
9. **Pillow + ffmpeg bumpers beat AI bumpers.** Motion models morph static type. Use an AI
   bumper only with no readable text in the keyframe. *Observed 2026-04.*
10. **Parallel runs work; the queue absorbs bursts.** Requests above the concurrency limit
    are queued; a full queue returns `429` with `Retry-After` and charges nothing.
    *Verified 2026-12 (earlier platform returned 400 at 4 concurrent, observed 2026-04).*
11. **An accented voice reading formal Arabic still sounds formal.** Write real dialect
    vocabulary (`references/05-voice-and-dialect.md`). *Observed 2026-04, re-check.*
12. **Audio tags + `speed` + `apply_text_normalization: off` make brand delivery.** Low
    stability, high style, speed 0.90-0.95, one tag per beat, no SSML breaks.
    *Parameters verified 2026-12; values observed 2026-04 on v3.*
13. **Real photos beat generated landmarks, and Wikimedia needs a real User-Agent.** Missing
    or generic agents get 403; give real contact details and credit the licence.
    *Verified 2026-12 (Wikimedia policy).*
14. **The real SVG logo makes the brand-reveal keyframe.** Rasterise it, composite glow and
    particles, animate gently, end on a drawn lockup. *Observed 2026-04.*
15. **Illustrated style is a LOOK token, not a new tool.** Same pipeline, painterly
    descriptors, no mixing registers in one film. *Observed 2026-04, re-check.*
16. **Multi-aspect is one setting.** `aspect` in the jobs file and the manifest; Kling 2.5
    Turbo has no aspect field, so the keyframe's shape decides the clip; bumpers must match.
    *Spec verified 2026-12; "clip follows keyframe" inferred, check the first clip.*

Also new since 2026-04: the API base is `https://api.higgsfield.ai` (verified 2026-12; the
older `platform.` host was used in 2026-04), Soul standard's `resolution` is now `2K`/`4K`
(was 720p/1080p), and outputs are deleted after about 7 days, so download at once.

## References

- `references/01-higgsfield-api.md` - auth, endpoints, lifecycle, idempotency, limits, billing, uploads. Read before the first paid run.
- `references/02-models.md` - job -> model -> fallback table with check status. Read when choosing or updating models.
- `references/03-aspect-ratio.md` - per-model aspect behaviour, focus crops, 9:16 vs 16:9. Read before generating keyframes.
- `references/04-characters-and-prompts.md` - portraits, identity blocks, LOOK tokens, camera vocabulary, illustrated style. Read while writing prompts.
- `references/05-voice-and-dialect.md` - ElevenLabs settings, audio tags, Gulf dialect sheet, choosing voices, music. Read before any voice work.
- `references/06-safety-and-consent.md` - adult casts, consent, moderation, pre-batch audit. Read before writing the cast.
- `references/07-resilient-runs.md` - journal, resume, reset, spend gate, probing. Read when a run fails or before a large batch.
- `references/08-assembly.md` - manifest, beats, voice fit, music bed, installs. Read before assembling.
- `references/09-keyframes-photos-and-logos.md` - Commons photos and licences, SVG logo keyframes. Read when using real photos or the logo.
- `references/10-motion-library.md` - motion prompt starting points and the do-not list. Read while writing motion prompts.
- `examples/` - `lumora-story.md` (beats, VO in two languages, command order), `lumora-jobs.json`, `lumora-film.json`.
