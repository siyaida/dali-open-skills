# Changelog

## 2.0.0 — 2026-12-07

- Merged two private skills (the Higgsfield knowledge skill and its executable video pipeline) into one open skill; the client campaign, people, paths, hosts and voice IDs are gone, and the example is the fictional brand Lumora.
- New `submit.py`: stdlib Higgsfield client with staged batch jobs, `@url`/`@output`/`@file` references, a journal, deterministic `Idempotency-Key`, fresh-connection polling, 429 `Retry-After` handling, auto-crop to the film aspect, `estimate`, `probe` via the estimate endpoint, `upload`, `spec`, dry run by default and a `--max-usd` cap.
- Moved to the current API base `https://api.higgsfield.ai` and the documented auth names; model table rebuilt from the public OpenAPI spec (Soul standard, Kling 2.5 Turbo, Hailuo 2.3) with check status per row.
- Every gotcha is now marked "verified 2026-12" or "observed 2026-04, re-check"; billing corrected (failed and `nsfw` are not charged per the current docs).
- `tts.py` defaults to `eleven_v4` with fallback to `eleven_v3` and `eleven_multilingual_v2`, adds Voice Library search, auditions, Music (`music_v2_5`) and sound effects; no voice IDs ship, only selection criteria.
- `logo_bumper.py` rewritten on Pillow + ffmpeg + libass (no browser): any aspect, staggered lockups, right-to-left text shaped correctly.
- `build_film.py` replaces the per-campaign shell script: a JSON manifest with locales, clip and still beats, continuous or per-beat voice with atempo fit, constant or sidechain music, poster and checks.
- New `keyframe_tools.py`: focus-point crop, Wikimedia Commons fetch with a policy-conformant User-Agent and an automatic credit file, SVG to PNG, logo-emergence keyframe.
- Added consent rules (likeness and voice), the no-photoreal-minors rule as policy, and cross-platform install routes.
