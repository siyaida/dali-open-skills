# StoryVid Pipeline

> Point it at a folder and get a repeatable AI story-film project: a free animatic first, then the real bilingual film.

AI video credits burn fast when you discover in the final render that a caption is too short
or the montage drags. StoryVid makes the first step a free ffmpeg animatic that uses the same
edit list as the final film, so the cut is approved before anything is generated. It then
runs text-to-video, voice-over, music and assembly from one config file, with Arabic captions
that actually shape correctly.

## What you get

| Output | Made by | Cost |
|---|---|---|
| A project folder with `shots.py`, scripts, `.env`, `.gitignore` | `scaffold.py` | free |
| `out/pilot-<story>-<loc>.mp4`: placeholder cards, real captions, exact timing | `pilot.py` | free |
| `public/clips/*.mp4`: one generated clip per shot, resumable | `t2v_pipeline.py` | paid |
| An app-screen beat built from a real screenshot | `app_demo.py` | free |
| `public/audio/*.mp3`: instrumental music bed + VO lines | `gen_audio.py` | paid |
| `out/<Project>-<Story>-<LOC>.mp4`: final film per language | `assemble.py` | free |
| A delivery message on your webhook | `notify_webhook.py` | free |

## Example

"Storyvid this folder for Drape - a 22-second vertical ad, English and Gulf Arabic, a seller
photographs a new abaya and Drape shows it on a model."

Claude scaffolds the project, rewrites `shots.py` (four shots, two VO lines per language,
end card "Try it on before it exists." / drape.example), renders
`out/pilot-demo-en.mp4` and `out/pilot-demo-ar.mp4` in about five seconds, and asks you to
approve the timing. After approval it asks for a spending cap, shows the plan
("4 clips, 20 s of video"), generates, and assembles `out/Drape-Demo-EN.mp4` and
`out/Drape-Demo-AR.mp4`.

## Requirements

- Python 3.10+ with Pillow (`pip install pillow`).
- ffmpeg with libass: Windows `winget install --id Gyan.FFmpeg -e`; macOS
  `brew install ffmpeg-full`; Debian/Ubuntu `sudo apt install ffmpeg`.
- Keys for the paid steps: `ARK_API_KEY` (BytePlus ModelArk, Seedance) and
  `ELEVENLABS_API_KEY`. Optional `DELIVERY_WEBHOOK_URL`.
- Cost: the pilot and assembly are free. Generation depends on your provider prices
  (about 20-30 s of video, under a minute of music and a few hundred TTS characters per
  film). Time: about 5 s per pilot, a few minutes of generation per batch.

## Install

```
/plugin install brand-and-media@dali-open-skills
```

Manual: copy `skills/storyvid-pipeline` to `~/.claude/skills/`.

## How it works

```
folder -> scaffold -> shots.py (the one config)
                        |
               PILOT (ffmpeg, free) -- review, edit, repeat until approved
                        |
       spending cap -> text-to-video -> voice + music   (dry run first, resumable)
                        |
               ASSEMBLE (same edit list) -> final film per language -> optional webhook
```

## Gotchas it already knows

- Seedance 2.x rejects reference images with real faces: people come from text, products may be images.
- Seedance 2.x generates audio by default; the script turns it off so your mix stays clean.
- ASS caption styles must have `Spacing` 0 or Arabic letters fall apart.
- Homebrew's plain `ffmpeg` has no libass; `ffmpeg-full` does.
- The ElevenLabs Music API still defaults to a model being retired; the script names `music_v2_5`.
- Arabic voice-over sounds local only when the script is written in dialect, without diacritics.
- `amix` normalisation quietly lowers the voice with each added line; the mix uses `normalize=0`.
- Webhooks cannot upload files; the delivery step posts a link and never pretends otherwise.

## Limits

- It does not lock a face across clips; a strong identity block plus fast cuts hides most drift.
- No lip-sync or talking-head shots.
- Voice IDs and prices are not bundled; you choose voices and enter your own prices.
- The pilot cards show Latin text only (Arabic lives in the burned-in captions).

## Origin

Distilled from a real production run of six bilingual story films in 2026. Examples use the
fictional brand Drape.
