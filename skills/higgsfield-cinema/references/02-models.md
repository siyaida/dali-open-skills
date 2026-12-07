# 02 - Which model for which job (checked 2026-12-07)

Model ids change every few months and Higgsfield's catalog is larger than its public OpenAPI
spec. Each row says how the id was checked. Never guess an id: copy it from the model's page
in the Higgsfield console, or from `submit.py spec`.

| Job | Recommended | Fallback | Status |
|---|---|---|---|
| Character portrait, establisher (text to image) | `higgsfield-ai/soul/standard` (`aspect_ratio` 1:1 ... 9:16, 16:9, 21:9; `resolution` 2K or 4K; `num_images` 1-4) | `higgsfield-ai/soul/v2/standard` (Soul 2, the id the quickstart uses; check its fields in the console) | verified 2026-12 (spec + quickstart) |
| Character-locked keyframe (portrait as reference) | a reference-image model from the console (Soul ID / reference tools, Nano Banana, Seedream edit) | `bytedance/seedream/v4/edit` with `image_urls: [portrait]` | ids not in the public spec: re-check. Seedream v4 Edit observed 2026-04 |
| Image to video (the motion) | `kling-video/v2.5-turbo/pro/image-to-video` (`prompt`, `image_url`, `duration` 5 or 10, `cfg_scale`, `negative_prompt`) | `kling-video/v2.5-turbo/standard/image-to-video` (cheaper), `minimax/hailuo-2.3/standard/image-to-video` (`duration` 6 or 10) | verified 2026-12 (spec) |
| Newer motion models | Kling 2.6, Kling 3.0, Seedance 2.0 / 2.5 are on Higgsfield's API price list (2026-09); Kling 4.0 was released 2026-10-15 and is on Higgsfield's model menu | - | API ids not verified: copy from the console, then `submit.py probe` |
| Text to video (abstract plates) | `kling-video/v2.5-turbo/pro/text-to-video` | Seedance via BytePlus ModelArk (see the storyvid-pipeline skill) | verified 2026-12 (spec) |
| Logo bumper, end card, UI beat | Pillow + ffmpeg (`logo_bumper.py`, `build_film.py` still beats) | - | no AI: type stays sharp |
| Voice-over | ElevenLabs `eleven_v4` | `eleven_v3`, then `eleven_multilingual_v2` | verified 2026-12 (ElevenLabs models page) |
| Music bed | ElevenLabs Music `music_v2_5`, `force_instrumental: true` | a licensed track you own | verified 2026-12; always send `model_id` (the API default `music_v1` is scheduled for removal 2027-01-31) |
| Sound effects | ElevenLabs `eleven_text_to_sound_v3` | - | verified 2026-12 |

## Models from the 2026-04 run (may be retired)

Observed 2026-04, not re-tested; probe before use:

- `kling-video/v2.1/pro/image-to-video`: 1080x1920 at 24 fps from a 9:16 keyframe,
  `duration` 5 or 10.
- `higgsfield-ai/dop/standard`: 720x1280 at 30 fps from a 9:16 keyframe; accepted unknown
  fields without an error (gotcha 2).
- `higgsfield-ai/dop/turbo`: returned 960x960 squares even from 9:16 input.
- `bytedance/seedream/v4/text-to-image`: always returned 2048x2048 whatever the
  `aspect_ratio` (gotcha 1).

## Re-check in two minutes

1. `python ${CLAUDE_SKILL_DIR}/scripts/submit.py spec` lists the models and fields in the
   public spec (no key needed). It is a subset of the catalog.
2. Open the model's page in the Higgsfield console for its id, fields and price.
3. `submit.py estimate <model> --args '{...}'` prices a body without generating anything.
4. A neutral cross-check of what is live: an aggregator catalog (for example the treg
   catalog, OpenRouter, Replicate or fal) listed Kling v2.1, v2.5 Turbo, v2.6 and v3.0 on
   2026-12-07. Those ids belong to those platforms, not to Higgsfield.

## Pricing

This skill ships no prices: they differ by model, resolution, duration and plan. Fill
`pricing_usd` in the jobs file (`per_job` or `per_second`), or run with `--estimate` to ask
the API. Without prices, `submit.py` only runs with `--confirm-unknown-cost`.
