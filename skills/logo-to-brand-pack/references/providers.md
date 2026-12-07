# Providers: which model for which job

Read this when you pick a generative model, when a provider is missing, or when a call fails and you need
the fallback. The agents read it too (their prompts point here).

The pipeline is provider-agnostic. `args.json` lists the providers the user allows, in order of
preference (`"providers": ["fal", "Replicate", "ElevenLabs direct (voice)"]`); each agent uses the first one
that offers the job. Keys come from environment variables only and are never printed.

Model names below were checked on **2026-12-07** against the vendors' model pages and catalogs (sources at
the end). They change every few months. Before a run, confirm with the provider's own listing:
`treg catalog_search "<job>"`, the fal model gallery, `replicate.com/collections/<collection>`, or the vendor's
models page. If a named model is gone, take the newest model of the same family, pilot it, and note the
change in the agent's report.

## The table

| Job (agent) | Recommended | Fallback | Notes |
|---|---|---|---|
| **Logo clean-up**, mark only (brand) | An image-edit model with a reference input: Gemini 3 Pro Image (`gemini-3-pro-image`) | GPT Image 2 (`gpt-image-2`), FLUX Kontext Pro | Accept only after registration and a difference check. Never for lettering. Many raster logos need no model at all: a classical trace wins on straight-edged marks. |
| **Image library** (images) | Gemini 3 Pro Image | Nano Banana 2 (`gemini-3.1-flash-image`, cheaper), GPT Image 2, Seedream 4.5 / 5, FLUX.2 Pro | Measured: about USD 0.034 per image through the cheapest treg provider (2026-11). Grade the whole series once afterwards. |
| **Image-to-video clips** (film) | MiniMax Hailuo 2.3 (768p) | Veo 3.1 Fast, Kling v3 / v4, Seedance 2.0 / 2.5, Wan 2.7 / 3.0 | Pilot one shot on two models first. Measured: eight Hailuo 2.3 clips USD 2.52; a Veo 3.1 Fast pilot USD 0.60 was rejected (cloth moved like a flag in wind). |
| **Voice-over** (film) | Gemini 3.8 Flash TTS (`gemini-3.8-flash-tts`) | ElevenLabs `eleven_v3` or `eleven_v4`, MiniMax Speech 2.8 HD | Transcribe every take and compare word for word. Measured: twelve auditions USD 0.10. Never clone a real person's voice without written consent. |
| **Music bed** (film) | Lyria 3.5 (`lyria-3.5`) or the short-clip model (`lyria-3-clip-preview`) | ElevenLabs Music (`music_v2_5`) | Music models ignore the key you ask for: measure the key, pitch-shift. Check for vocals with a transcriber. Measured: USD 0.16. |
| **Bumper sting** (bumper) | A sound-effect model: ElevenLabs `eleven_text_to_sound_v3` | Short music clips cut and layered with ffmpeg | treg had no sound-effect model when checked; the sting was cut from four Lyria clips (USD 0.16). |
| **Voice-note transcript** (orchestrator, scout phase) | ElevenLabs Scribe (`scribe_v3`, or `scribe_v2`) | Any speech-to-text with the source language | treg had no audio-file transcription when checked: this step leaves treg. Say so. |
| **Company research** (copy) | WebSearch and WebFetch | A SERP API through treg (about USD 0.0004 a call, 2026-11) | Read the Wayback Machine when the company's own domain is a holding page. |
| **Title rendering** (film) | Chromium through Playwright, brand fonts | none | Never ffmpeg drawtext for Arabic or other complex scripts. |
| **3D** (stills, bumper) | Blender, local GPU | Runpod GPU pods | See `blender.md`. |

## Where each provider stands (2026-12-07)

| Provider | Covers | Key | How to check what is live |
|---|---|---|---|
| **treg** (pay-per-call catalog over many vendors) | images (Gemini 3 Pro Image, Nano Banana 2, GPT Image 2 / 2.5), video (Hailuo, Veo 3.1 Fast, Seedance 2.5, Wan 3.0, MiniMax H3), voice (Gemini 3.8 Flash TTS, MiniMax Speech 2.8, Fish Audio S2.1), music (Lyria 3.5, Lyria 3 clip), SERP | the treg CLI login or MCP | `catalog_search` by job ("generate video from image"), then `catalog_get` for price and measured reliability |
| **fal** | images, image-to-video (Seedance 2.0, Veo 3.1 and Fast, Kling v3 Pro), audio | `FAL_KEY` | the fal model gallery; endpoint ids look like `fal-ai/veo3.1/fast/image-to-video` |
| **Replicate** | images (Nano Banana 2, GPT Image 2, FLUX.2, Seedream 4.5 / 5), video (Hailuo 2.3, Veo 3.1 and Fast, Seedance 2.0, Kling v3 / v4, Wan 2.7) | `REPLICATE_API_TOKEN` | `replicate.com/collections/text-to-image` and `/image-to-video` |
| **Google AI (Gemini API)** | Gemini image models, Gemini TTS, Lyria | `GEMINI_API_KEY` | the models page in Google AI Studio's docs (Veo was not listed there when checked; use fal or Replicate for it) |
| **ElevenLabs** | TTS (`eleven_v4`, `eleven_v3`, `eleven_multilingual_v2`), Scribe STT, music (`music_v2_5`), sound effects (`eleven_text_to_sound_v3`) | `ELEVENLABS_API_KEY` | `elevenlabs.io/docs/overview/models` |
| **Runpod** | GPU pods for Cycles renders | `RUNPOD_API_KEY` | `runpodctl pod list` and `runpodctl volume list` (runpodctl 3.1.2, 2026-12-07; lists what is billing) |

## Spending rules (every agent)

1. The orchestrator agrees caps with the user before launch: `caps.imagesUsd`, `caps.videoUsd`,
   `caps.voiceUsd`, `caps.soundUsd` (defaults 8, 30, 5, 3), plus `render.runpodCapUsd` for cloud GPUs.
2. Pilot first: one image, one clip, one voice take before a batch.
3. Every paid call is one JSON line in `<agent folder>/_work/spend.jsonl`:
   `{"ts": "...", "agent": "film", "provider": "treg", "model": "Hailuo 2.3", "job": "clip 3", "usd": 0.315, "note": ""}`.
4. Before each call, compare the running total with the cap. A call that would pass the cap is not made.
5. `scripts/spend_report.py <root>` sums every log against its cap and against the agents' reports. QA runs
   it; the final message quotes it.
6. Do not call a balance tool first unless the user asks; set caps and report spend instead.

## Measured costs (two real runs, kept as dated measurements)

| | Run A, 2026-11-17: law firm, AR + EN, researched facts | Run B, 2026-11-18: contractor, FR + EN + AR, dummy data |
|---|---|---|
| Generative total | **USD 5.78**: film 3.38 (clips 3.12, music 0.16, voice 0.10), images 1.44, logo passes 0.77, sting 0.16, research 0.03 | **USD 5.53**: films 4.03, images 1.20, sting 0.16, logo 0.14, research 0 |
| Cloud GPU | USD 0 (720p bumper rendered locally in about ten minutes) | USD 0 (local GPU) |

Prices were the providers' prices on those dates; check today's before you quote a client.

## Sources checked 2026-12-07

- ElevenLabs models: https://elevenlabs.io/docs/overview/models
- Google AI Studio models (Gemini image, TTS, Lyria): https://aistudio.google.com/docs/models
- Replicate collections: https://replicate.com/collections/text-to-image and https://replicate.com/collections/image-to-video
- fal image-to-video overview (dated 2026-06-28): https://fal.ai/learn/tools/best-image-to-video-apis-2026
- runpodctl releases and README (3.1.2, 2026-12-04): https://github.com/runpod/runpodctl
- treg catalog search, run the same day (no paid calls)
