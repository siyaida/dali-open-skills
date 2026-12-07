# Changelog

## 2.0.0 — 2026-12-07

- Open-source release. The example is now the fictional brand Drape; no real client, voice or path remains.
- Scaffold command uses `${CLAUDE_SKILL_DIR}`; scaffold also writes a `.gitignore` that keeps `.env` and generated media out of git.
- Paid steps are dry runs by default, need `--run --max-usd N`, and log estimates to `out/spend-ledger.jsonl`; prices live in `CONFIG["pricing"]`.
- Default text-to-video model moved to Seedance 2.5 (`dreamina-seedance-2-5-260628`), with 2.0 as fallback; `generate_audio` is now sent as `false` (the 2.x default is true) and `resolution` is explicit.
- Voice-over defaults to `eleven_v4` with automatic fallback to `eleven_v3` and `eleven_multilingual_v2`; music names `music_v2_5` and `force_instrumental` (the API default model is being retired).
- Voice IDs removed; `gen_audio.py voices` searches the public Voice Library, and the docs explain how to choose and audition.
- Slack-only delivery replaced by a generic, preview-first `notify_webhook.py` (Slack, Discord or JSON).
- Cross-platform fonts and ffmpeg checks (libass detection, Homebrew `ffmpeg-full` note); captions run ffmpeg from the `.ass` folder so Windows paths need no escaping; end-card caption layout fixed.
- New `pilot.py --real-clips` mixed pilot, `assemble.py --dry-run`, `t2v_pipeline.py --only/--reset`, and a job-to-model table with verified and observed markers.
- Consent rule added: real people's likeness or voice only with written consent; adult cast only.
