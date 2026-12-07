# Changelog

## 2.0.0 — 2026-12-07

- Renamed from the private `promovid-seedance-elevenlabs`; examples now use the fictional brand Lumora and no real client, repo or path remains.
- Install steps are cross-platform (winget, Homebrew, apt/pip) with ids checked on 2026-12-07; a new `preflight.py` prints only what is missing for the current OS.
- New `analyze_reference.py`: download, probe, cut detection, frames and contact sheet in one command (works on Windows without glob input).
- New `gen_assets.py`: Seedance image-to-video, plates and ElevenLabs music from one jobs file, dry run by default, `--max-usd` cap, journaled task ids and a spend ledger.
- Seedance updated to the 2.5 / 2.0 model ids, with the verified first-frame `ratio: "adaptive"` rule, `generate_audio: false`, and the no-real-faces rule.
- ElevenLabs Music now always sends `model_id: "music_v2_5"` and `force_instrumental` (the API default model is scheduled for removal).
- Remotion guidance moved to 4.0.548 with exact-version pinning, `<Video>`/`<Audio>` from `@remotion/media`, numeric volumes, and the licence check (free up to 3 people).
- yt-dlp guidance adds the JavaScript runtime (deno) requirement for YouTube.
- Consent and copyright rules added: the reference is style only; no real likeness or voice without consent.
