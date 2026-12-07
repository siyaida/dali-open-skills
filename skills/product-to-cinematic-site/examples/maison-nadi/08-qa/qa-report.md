# QA report — Maison Nadi placeholder build (example)

> Short on purpose. A real run's QA agent writes the same sections with every language, viewport and
> fallback walked; this one records what was checked on the placeholder build that ships with the skill.

## What was tested and how (2026-12-07)

- `npm install && npm run build` in `site/` on Node 22 with Vite 8.4.1: four pages (`/`, `/ar/`, `/en/`,
  `/fr/`) and `404.html` rendered; postbuild checks passed; 25 placeholders listed (every still, film,
  frame sequence and product photo).
- `validate_copy.py 02-copy --brand 01-brand`: `ok` for `ar`, `en` and `fr`.
- `vite preview` served `dist/`; the served `<title>` was checked before any capture. Headless Chromium
  (Playwright, software WebGL) at 1440×900 scrolled the whole page in Arabic, English and French: no
  console errors. Beats were captured in English and Arabic.
- `contact-sheet-desktop.jpg`: one frame per beat, English and Arabic.

## Findings

- Every beat renders with placeholders: the hero film window through the arcs, the shader weave, the
  light "day" panels with white product cards, the wardrobe swatches re-dressing the mark, the curved
  cloth-wipe chapters, the 3D playground, the closing form.
- The 3D mark in `play` sits a little low in a 1440×900 frame. Acceptable for an example; a real run would
  tune the camera.
- Weight of this build: `dist/` about 3.8 MB (hashed JS, CSS and fonts about 1.4 MB). Three.js is a lazy
  chunk.

## What nobody checked (needs a human)

- Motion at real frame rate: headless Chromium renders WebGL in software at a few frames a second, so only
  stills were judged.
- Safari on macOS and iOS, a real phone, the 390×844 and 820×1180 layouts beat by beat.
- A native read of the French and Arabic copy (lists in `02-copy/copy-notes.md`).
- Real media: with real stills and films every beat needs a fresh look (legibility over images, grading).
