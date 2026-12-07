# Which model for which job (verified 2026-12-07)

Model IDs change every few months. Each row says where the ID was checked. Before a paid run,
confirm the ID still exists in the provider's model list; never guess an ID.

| Job | Recommended | Fallback | Notes |
|---|---|---|---|
| Story shots with people (text-to-video) | Seedance 2.5 `dreamina-seedance-2-5-260628` (BytePlus ModelArk) | Seedance 2.0 `dreamina-seedance-2-0-260128`; cheaper drafts on `dreamina-seedance-2-5-flash-261115` or `dreamina-seedance-2-0-fast-260128` | 2.5: 4-30 s, up to 4K. 2.0: 4-15 s, up to 4K. Flash/fast/mini: up to 720p. Verified on the ModelArk model list. |
| Product or object motion (image-to-video) | Same Seedance model with an `image_url` item, role `first_frame` or `reference_image` | Kling via Higgsfield (see the higgsfield-cinema skill) | Products are fine as references. Real human faces are not (see seedance.md). |
| Voice-over | ElevenLabs `eleven_v4` | `eleven_v3`, then `eleven_multilingual_v2` | v4 is the current flagship (90+ languages, audio tags). v3 is "previous generation" but live. Verified on the ElevenLabs models page. Arabic-dialect behaviour was observed on v3 and multilingual v2 in 2026; re-check it on v4 with a short audition. |
| Music bed | ElevenLabs Music `music_v2_5` with `force_instrumental: true` | `music_v2` | The API default is still `music_v1`, which is scheduled for removal on 2027-01-31. Always send `model_id`. |
| Sound effects (optional) | ElevenLabs `eleven_text_to_sound_v3` via `POST /v1/sound-generation` | `eleven_text_to_sound_v2` (removal scheduled 2027-03-01) | 0.5-30 s, `loop: true` for ambience beds. |
| App UI beat | `app_demo.py` (Pillow + ffmpeg, no AI) | - | Never send UI or text through a video model; it warps glyphs. |

## How to re-check in two minutes

- ModelArk: open the BytePlus ModelArk "Model list" page and search "seedance". Also check
  your account's model activation: a model must be enabled in the console before the API
  accepts it.
- ElevenLabs: `GET https://api.elevenlabs.io/v1/models` with your key lists every model your
  account can use (`can_do_text_to_speech` per model).
- A neutral cross-check of what is live across providers: a model aggregator's catalog (for
  example the `treg` catalog, OpenRouter, Replicate or fal) lists current Seedance, Kling,
  Veo and Wan versions with prices.

## Pricing

Prices differ by provider, resolution, region and plan, and change often, so this skill ships
none. Put your own numbers in `CONFIG["pricing"]`; the scripts then show an estimate and
enforce `--max-usd`. Without prices they still run, but only with `--confirm-unknown-cost`.
