# Changelog

## 2.0.0 — 2026-12-07

- The example is now a fictional brand (Maison Nadi, AR/EN/FR) with no real photos, logos or claims; its
  site source builds offline with labelled placeholders, and its mark is drawn by a script so the brand
  chain (draw, trace, lockups) rebuilds for free.
- The default build path is the Agent tool: seven agent files in `agents/` hold every job; the workflow
  script is optional and reads the same files.
- New `gen_video.py` for OpenRouter's video API: model list with first/last-frame support, capability
  check, silent by default, spend cap, dry run, and `--resume` so a submitted film is never paid twice.
- `gen_image.py` rewritten: `--help`, `--dry-run`, `--cap`, routers filtered from `--list`, clear errors.
- New `validate_copy.py` (keys, ids, emphasis, logo strings, French spacing, Arabic digits, control
  characters) and `contact_sheet.py` (images or sampled film frames).
- The site reads the mark's geometry from the traced file, so a new mark needs no code change.
- Deploy moved behind a confirmation gate, with the Netlify lessons folded in: stale token, deploy only
  `dist/`, always `--site`, a parent `netlify.toml` taking over, forms off on new sites.
- Models and packages re-verified (Vite 8.4.1, GSAP 3.15.1, three 0.187.0); a dated job → model →
  fallback table replaces remembered model names.
- A spending cap is asked up front; machine-specific paths, accounts and identities removed.
