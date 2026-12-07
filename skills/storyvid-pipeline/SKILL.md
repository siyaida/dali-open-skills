---
name: storyvid-pipeline
description: >-
  Scaffolds a repeatable, pilot-first AI story-film project into any folder and runs it in the
  same steps every time. A free ffmpeg animatic locks timing, structure and captions before any
  paid generation; then Seedance text-to-video (people from text), ElevenLabs voice-over and
  music, an optional real app-UI composite beat, and ffmpeg assembly with correctly shaped
  Arabic captions and music ducking. One shots.py drives both the pilot and the final film.
  Use when the user says "scaffold a video project", "storyvid this folder", "set up a
  story-film pipeline", "make a pilot video then generate the real one", "bilingual Arabic
  English ad film", or points at a folder and wants a repeatable AI video pipeline.
license: MIT
compatibility: >-
  Needs Python 3.10+, Pillow, and an ffmpeg build with libass (Windows Gyan.FFmpeg, macOS
  brew ffmpeg-full, Linux distro ffmpeg). Paid steps need ARK_API_KEY (BytePlus ModelArk,
  Seedance) and ELEVENLABS_API_KEY. Optional DELIVERY_WEBHOOK_URL. Works on Windows, macOS, Linux.
metadata:
  version: "2.0.0"
  last-verified: "2026-12-07"
---

# StoryVid Pipeline

Scaffold a repeatable AI story film into a folder and run it through the same proven steps.
The rule that matters most: **pilot first, generate second.** Nothing paid runs until a free
ffmpeg animatic has proven the timing, the cut and the caption placement.

Everything brand-specific lives in one `shots.py`. The bundled example is Drape, a fictional
virtual try-on app (`drape.example`), in English and Gulf Arabic.

## Workflow

```
0. SCAFFOLD  python ${CLAUDE_SKILL_DIR}/scripts/scaffold.py <folder>   project tree + shots.py
1. PILOT     python assets-gen/pilot.py demo        out/pilot-demo-<loc>.mp4      FREE
             review with the user, edit shots.py, re-run until approved
2. VISUALS   python assets-gen/t2v_pipeline.py      plan + estimate (dry run)     PAID
             ... --run --max-usd N                  public/clips/*.mp4
             python assets-gen/app_demo.py          optional app-UI beat          FREE
3. AUDIO     python assets-gen/gen_audio.py         plan + estimate (dry run)     PAID
             ... --run --max-usd N                  public/audio/*.mp3
4. ASSEMBLE  python assets-gen/assemble.py demo     out/<Project>-Demo-<LOC>.mp4  FREE
5. DELIVER   python assets-gen/notify_webhook.py    preview; --send after OK     OPTIONAL
```

Steps 1 and 4 read the same EDL, so an approved pilot is the final film's structure;
assembly only swaps placeholder cards for real clips. Run every project command from the
project folder (or set `STORYVID_ROOT`).

## Step 0 - Scaffold and brief

1. Ask for: the folder, the brand (name, colours, URL, logo), the audience and languages,
   the story in one sentence, and the length (20-30 s works for social).
2. Run `python ${CLAUDE_SKILL_DIR}/scripts/scaffold.py <folder> --name <Project>`. It copies
   the scripts into `<folder>/assets-gen/` (the project owns them), writes `shots.py`, an
   empty `.env`, a `.gitignore` that excludes `.env` and generated media, and a README.
3. Rewrite `shots.py` for the brand: identity blocks, `T2V_SHOTS`, `MUSIC`, `VO`, `STORIES`
   (segments, captions, VO times, duck windows). Keep every cast member an adult.

## Step 1 - The pilot (always first)

`pilot.py` renders each EDL segment as a labelled card (beat number, shot name, prompt,
duration), concatenates to the exact timeline, burns in the real ASS captions and lays any
existing VO on a silent bed. Zero API calls. Use it to answer: does the story beat out, are
captions on screen long enough and shaped correctly (Arabic), is the montage too fast, does
the end card land? Show the user, iterate `shots.py`, re-run. **Get an explicit approval of
the pilot before step 2.**

## Steps 2-3 - Generate (only after approval)

- **Ask for a spending cap first.** Each paid script defaults to a dry run that prints the
  plan and an estimate. Spending needs `--run --max-usd N`. If `CONFIG["pricing"]` is empty
  the estimate is unknown and the script also needs `--confirm-unknown-cost`; fill prices
  from the provider's price page when you can. Every paid call is logged to
  `out/spend-ledger.jsonl`; report the total at the end.
- **Visuals:** `t2v_pipeline.py` submits all shots, polls, downloads, and journals task ids
  in `assets-gen/t2v-tasks.json` so a re-run resumes instead of re-billing. People come from
  text only; never pass a photo of a person as a reference (the provider rejects real faces,
  and likeness needs consent). Read `references/seedance.md`.
- **App-UI beat (optional, free):** `app_demo.py` drops a clip frame into a real app
  screenshot's hotspot and animates upload, scan and results. Read
  `references/app-ui-composite.md`.
- **Audio:** `gen_audio.py` makes the music bed (`music_v2_5`, instrumental) and VO lines.
  Voice IDs are placeholders until you choose: `python assets-gen/gen_audio.py voices
  --language ar --accent saudi` searches the public Voice Library for free; audition two or
  three on the real script. Read `references/elevenlabs.md` for dialect writing rules.
- Pull one frame from every clip and listen to every VO line before assembling.

## Step 4 - Assemble

`assemble.py demo` fits each clip to its EDL slot, concatenates, burns captions, ducks the
music under the VO and appends the end card. `--dry-run` prints the ffmpeg command. Read
`references/ffmpeg-assembly.md` for the Arabic caption rules (style `Spacing` must be 0).

## Step 5 - Deliver (optional, outward-facing)

`notify_webhook.py` previews a message listing the films. Webhooks cannot upload files:
upload the MP4s where the team can reach them, pass `--link`, confirm with the user, then
`--send`. Never claim a file was delivered when only a message went out.

## Golden rules

1. Pilot before you pay, and get the pilot approved.
2. One config: all creative and brand data in `shots.py`.
3. Spending cap up front; dry run first; checkpoint everything; report spend.
4. Look at every generated frame before assembly.
5. Adults only; real people's likeness or voice only with consent; demo data in UI shots.

## References

- `references/models.md` - job to model to fallback table, verified 2026-12; read before any paid run.
- `references/seedance.md` - text-to-video payload, the no-real-faces rule, prompt shape.
- `references/elevenlabs.md` - music and TTS payloads, Arabic dialect rules, choosing voices.
- `references/ffmpeg-assembly.md` - installing ffmpeg with libass, captions, ducking, encode.
- `references/app-ui-composite.md` - the free app-screen beat.
- `references/gotchas.md` - the full list, marked verified or observed.
