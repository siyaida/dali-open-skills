# The pipeline, agent by agent

Read this when you plan a run (time, spend, what to look at), or when an agent's output looks thin and
you want to know what a good one contained.

Numbers come from two real runs, kept here as dated measurements:

- **Run A (2026-11-17):** a law firm; Arabic + English; facts researched. Input: a 1280×726 JPEG logo
  card and a 56-second voice note. Nine agents, about 780k subagent tokens, 284 tool calls, about 5 h end
  to end including one resumed agent.
- **Run B (2026-11-18):** a building contractor; French + English + Arabic; dummy data for a later swap.
  Input: a 1774×887 JPEG logo card, no brief. About 4.4M subagent tokens, 1,792 tool calls, 5 h 37 min in
  one run with no restarts. 3.1 GB on disk, 1.1 GB of it the bumper's 16-bit frames.

The longest chain sets the time. In run A: brand 66 → stills 34 → bumper 52 → film 87 → QA 41 minutes.
The orchestrator's own work (scout, brief, checks, hub) comes on top.

## 0. Scout (orchestrator, before any agent)

| Do | Why |
|---|---|
| Create the root, copy the logo and brief material into `00-source/`, Read the logo | agents only read from there |
| `python scripts/scout_tools.py` | Blender, GPU, ffmpeg, Node, Chrome, Python modules, disk space, which provider keys are set (names only) |
| Transcribe a voice note (see `providers.md`) | the brief quotes the client's words |
| Search for the company once in each script (skip in dummy mode) | is it real, where, what does it claim publicly |
| Agree settings and caps with the user | changing them mid-run costs re-renders |
| Write `00-source/BRIEF.md` and `00-source/args.json` from `templates/` | the single source of truth |

Spend: a few cents at most, plus the transcription.

## 1. Foundation (both must finish before wave 2)

### brand → `01-brand/` · run A 66 min · USD 0.77
SVGs for the lock-up, the mark, each wordmark line and each separable part (single-colour and brand
colour) with `svg/index.json`; 4096 px PNGs in four colourways; favicons; og-image; the motif as SVG;
full-frame backgrounds; `tokens.json` and `tokens.css`; OFL or Apache fonts with their licences and
`fonts.css`; `BRAND.md` with an honest fidelity note; a contact sheet.

Look at: source and vector side by side, the difference image, each part enlarged, the wordmark at about
6000 px, favicons at 16 to 96 px, the contact sheet.

Why an hour: the logo was 210 px wide. What worked: an AI re-render for the mark, accepted after
registration (edges within 0.3 source px); a classical EDSR ×4 upscale and matte for the lettering; AI used
only to clean edges, scored glyph by glyph (19 of 23 glyphs accepted at IoU 0.945 to 0.98).

### copy → `02-copy/` · run A 30 min · USD 0.03
`research.md` (fact, source URL, confidence), `copy.<lang>.json` per language with identical key paths
(1,059 paths in run A), `copy-deck.md`, `video-script.md`; in dummy mode also `facts-map.json`.

Check: `scripts/check_copy_keys.py 02-copy` passes; a hostile proof-read of every language.

## 2. Assets

### images → `03-ai-images/` · run A 25 min · USD 1.44
36 delivered images, 13 rejected takes, about USD 0.034 each. `originals/`, `full/`, `webp/`,
`webp/1280/`, video-size PNGs, `manifest.json` (purpose, aspect, `generic_place`, alt text per language
written from the picture), a contact sheet. One chroma-only grade over the whole series took off-palette
pixels from up to 49 % to under 1.5 % per image.

### stills → `04-blender/` · run A 34 min · USD 0
Geometry from the published SVGs (43 meshes, 305k triangles), two metal finishes, an eight-light rig, 12
stills, `<slug>-logo.blend`, `BLENDER-NOTES.md`. On a mid-range laptop GPU the whole 720p set rendered in
under a minute at 1024 samples, which is why stills are rendered at master sizes whatever the video size.

### bumper → `04-blender/bumper/` · run A 52 min · USD 0.16
Two 480p animatics reviewed on contact sheets (four fixes came from them), then 270 frames at 720p,
Cycles 160 samples, 594 s on the local GPU. Delivers the master with sound, a silent copy, a loop of at
most 6 s (WebM + MP4, under 0.6 MB in run A), ProRes 4444 alpha, poster, end card, `BUMPER-NOTES.md`.

Measured for later: 4.4 s per frame at 1080p (about 40 min local), 20 s per frame at 4K (about 3 h local;
about 45 min and USD 1.50 on two rented RTX 4090 pods, an estimate).

## 3. Build

### profile → `05-company-profile/` · run A 39 min · USD 0
HTML template + CSS + company config + copy JSON + tokens, then `build.py` (Playwright `page.pdf`) writes
one A4-landscape PDF per language (20 pages in run A, 24 in run B) and a bleed version of each. Every page
exported to PNG and read.

### website → `07-website/` · run A 75 min · USD 0
42 static pages in run A (21 per language), 48 in run B, from a Python generator; no framework, no CDN.
126 screenshots (42 pages × 3 widths), a reference audit, a language-switch test, reduced-motion and
no-JS checks. The home page transferred under 1 MB before the film played.

### film → `06-video/` · run A 87 min · USD 3.38
Voice: twelve TTS auditions, each read back word for word (USD 0.10). Motion: eight image-to-video clips at
768p plus one rejected pilot on another model (USD 3.12). Music: USD 0.16. Titles as Chromium-rendered
PNG layers. One 42 s film per language, web copies under 10 MB, captions, `FILM-NOTES.md`.

## 4. Integrate and QA → `08-qa/` · run A 41 min · USD 0
Copies films, captions, posters and WebM fallbacks into the site; plays the hero and the films in real
Chrome; re-shoots all pages; renders every PDF page; measures logo overlap against the source (IoU 0.92 to
0.95 for the flat logo in run A); lists cloud pods; runs `honesty_sweep.py` and, in dummy mode,
`data_swap.py`; fixes what it finds (ten fixes in run A); writes `QA-REPORT.md`, the root `README.md` and a
merged `OPEN-ITEMS.md` (83 raw lines became 56 numbered items in run A).

## 5. Orchestrator checks (after QA)
Read every report's `weak_points`. Open four images yourself: the bumper `endcard.png`, one profile
contact sheet, one film contact sheet, one home-page screenshot. Swap in any `<name>.new.pdf`. Run
`scripts/spend_report.py`. Then report to the user.

## 6. Hub and repository
See `hub-gate.md`.

## Rough budget for a new run

| | Two languages | Three languages |
|---|---|---|
| Generative spend | about USD 6 | about USD 6 (one more voice and title set; clips are shared) |
| Wall clock | about 5 h | about 5.5 to 6 h |
| Agent tokens | under 1M in run A | about 4.4M in run B: every builder renders, screenshots and reads one more language |
| Disk | 1 to 3 GB | about 3 GB; check free space at scout time |

A 1080p or 4K pass later adds a bumper re-render (above) and, if wanted, new clips at a higher tier.
