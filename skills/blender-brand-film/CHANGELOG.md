# Changelog

## 2.0.0 — 2026-12-07

- Rebranded both example films to the fictional studio Lumora, with an authored geometric SVG mark
  (arch, spark, wordmark) that traces and extrudes cleanly; the founder example now stars Sami, a
  fictional founder. Examples renamed to `claude-builds-the-logo` and `founder-at-the-desk`.
- Made the engine brand-agnostic: the tracer reads any SVG (ids, `data-group`, `data-finish`) or
  PNG, logo materials come from the trace, fonts and screens fall back cleanly, and the end card
  renders the traced SVG with the tagline from `film.BRAND`.
- Replaced every PowerShell script with cross-platform Python: `new_project.py`, `farm/farm.py`,
  `preflight.py`, `toolpaths.py` (finds Blender and FFmpeg on Windows, macOS and Linux).
- Added a spending cap on the farm (`create` needs `--max-usd`, refuses an estimate above it, rents
  nothing without `--yes`, tracks spend against the cap) and on ElevenLabs (`--max-credits`,
  measured spend, dry run by default). Every remote command has `--dry-run`.
- Added `preview.py`: a free, local, low-res animatic of the whole film with no cloud and no paid calls.
- Updated for December 2026: Blender 5.3 API (layered actions, `media_type`, Eevee id), runpodctl 3.x
  noun-verb commands, ElevenLabs `music_v2_5` and `eleven_text_to_sound_v3`, FFmpeg 7+ filter-script flag.
- Kept the measured costs ($5.31 and $3.02 per film, Nov 2026) as dated measurements next to a live
  price check, and fixed one wrong gotcha (`Mesh.set_sharp_from_angle` does exist in 4.1+).
- Added a consent rule for stylized figures of real people, and made publishing optional and generic
  (`references/delivery.md`) instead of tied to one host and one chat tool.
