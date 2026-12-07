# Changelog

## 2.0.0 — 2026-12-07

- The default launch path is now the Agent tool: `render_prompts.py` fills nine prompt files from
  `args.json`, agents report to `_reports/<role>.json`, and `status` says which wave can start. The
  Workflow script is kept as an optional accelerator that reads the same prompt files.
- Real client examples replaced by two fictional brands with authored SVG logos: Qistas Law Firm
  (Arabic and English, researched facts) and Orme Construction (French, English and Arabic, dummy data),
  trimmed to a representative set of inputs and outputs.
- Providers are pluggable: a job → recommended model → fallback table, verified 2026-12-07 against
  vendor pages, with spending caps, pilot-first rules and `spend_report.py`. Measured costs kept as dated
  measurements (USD 5.78 and 5.53).
- The delivery hub was rewritten as a generic template: codes come from environment variables and are
  hashed at build time (PBKDF2), two access levels, an allow-listed `_deploy/`, offline gate tests,
  stand-in fixtures, a live checker, and every studio detail read from config.
- New scripts, each with `--help`: `scout_tools.py`, `check_copy_keys.py`, `honesty_sweep.py`,
  `data_swap.py` (inventory, dry-run apply, check) and `spend_report.py`.
- Explicit confirmation gates before paid runs, cloud GPUs, deploys and pushes; no deploy, git or upload
  while the agents run.
- New references for Blender (headless GPU set-up, contrast check, Runpod with runpodctl 3.x) and for
  dummy-data runs; the gotchas were made generic and grouped by area.
- Removed: hard-coded author contacts and phone numbers, personal paths, a fixed git identity, and
  domain-specific deploy steps.
