# Product to Cinematic Site

> Any product source in (a URL, a PDF, photos, a brief); a localized, cinematic, beat-based scroll site with its own logo out.

Most product pages are brochures. This skill builds the kind of scroll story that makes a brand owner stop:
one hero object followed through 8 to 10 pinned beats, live WebGL, real product photos, every language
written by a copywriter rather than translated. It encodes a real production run: the order of work that
lets seven agents build in parallel, the honesty rules for a pitch, and the traps that cost time and money.

## What you get

| Output | Where |
|---|---|
| A facts file: every claim with its source, plus a "do not state" list | `00-source/` |
| A logo: an AI-drawn mark traced into separate vector pieces, with typeset name and baseline lockups in every script | `01-brand/` |
| Copy: a master and one transcreation per language (right-to-left included), with notes for native readers | `02-copy/` |
| Stills and films on the newest image and video models, with a manifest and a spend log | `03-assets/` |
| A Vite + GSAP + Lenis + Three.js site: one HTML file per language, designed fallbacks, a form, Open Graph images | `site/` |
| Contact sheets and a QA report that says what nobody saw | `08-qa/` |
| Optionally, a Netlify deploy behind a confirmation gate | a live URL |

## Example

You say: *"Make a cinematic site for Maison Nadi's linen scents, Arabic first, with English and French. The
founder reads French. It's a pitch."*

The skill asks for a spending cap, reads the source into a facts file, draws and traces a mark (a dome over
a bowl with a dew drop between them), typesets `MAISON NADI` / `ميزون ندي` with a baseline in each script,
writes a ten-beat brief, and launches the agents. About three hours later you get a site at `/`, `/en/` and
`/fr/` with the dew drop falling through the page, and a list of what still needs a human eye.

The fictional run ships in `examples/maison-nadi/`, including the full site source. It builds offline with
labelled placeholders: `cd examples/maison-nadi/site && npm install && npm run build`.

## Requirements

- Claude Code with the Agent tool.
- Node 20.19+ or 22.12+ (Vite 8), Python 3.10+ with Pillow, OpenCV, NumPy, Playwright, uharfbuzz and
  fonttools, and ffmpeg.
- `OPENROUTER_API_KEY` in the environment for images and films. A reference run spent about USD 19
  (logo 2.82, stills 2.03, films 14.11; measured December 2026). With no key the site still builds on
  placeholders.
- Optional: the Netlify CLI and an account, for the deploy.
- Time: about 4 hours end to end for three languages, most of it unattended.

## Install

```
/plugin install web-builds@dali-open-skills
```

Manual: copy `skills/product-to-cinematic-site` to `~/.claude/skills/`. To use the agents as named
subagents, also copy `agents/*.md` to `~/.claude/agents/` (optional; the skill works without them).

## How it works

```
scout ─► brand ─► brief + copy skeleton ─┬─► copy master ─► transcreators ─┐
                                          ├─► stills ─► films ──────────────┼─► integrator ─► QA ─► you look ─► deploy?
                                          └─► engine (against the skeleton) ┘
```

1. **Scout:** read the source, write sourced facts and what must not be said, collect the real photos.
2. **Brand:** construction prompts → image model → `trace_mark.py` → `make_lockups.py`; confirm names and baseline.
3. **Brief:** the beat table, asset tables and caps; a copy skeleton with fixed keys.
4. **Build:** seven agents in waves; the engine builds against the skeleton while copy and media are made.
5. **Look:** contact sheets per language; an honest list of what was never seen moving.
6. **Deploy**, only on request and after confirmation.

## Gotchas it already knows

- Describe the logo's construction, not its mood; image models redraw marks, so names are typeset, never generated.
- A copy skeleton with fixed keys is what makes parallel work possible.
- AI video rarely holds a logo: budget one attempt and design the beat to work with a still.
- Some video models add audio by default; the helper asks for silent films.
- Headless browsers render WebGL in software: agents judge stills, a human judges motion.
- White packshots on a dark page are white boxes: put them on light panels with multiply blending.
- Check the served page's title before screenshots; another dev server may hold the port.
- The Netlify CLI uploads everything in `--dir` and ignores `.gitignore`: deploy only `dist/`, always with `--site`.

## Limits

- It does not watch motion, test real Safari or read like a native speaker; it says so in the report.
- It never generates product photos, packs or faces. Without the maker's photos, the product beat shows placeholders.
- Model names and prices change monthly; the table in `references/models.md` is dated, and the agents re-check.
- The example site is a reference to read and adapt, not a library or a theme.

## Origin

Distilled from a real production run in December 2026 (a fragrance house, Arabic, English and French, ten
beats). The example uses a fictional brand.
