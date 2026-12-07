# Pipeline — each phase: what goes in, what comes out, what to look at, time and spend

Timings, agent counts and spend are measurements from one production run in December 2026 (a fragrance
house's textile range, Arabic + English + French, 10 beats). Your run will differ; treat them as a scale.

## 1. Scout — the source, whatever it is (inline, 20–40 min)

| Source the user gives | How to read it | What to take |
|---|---|---|
| A website or shop URL | Fetch the product, range, about and legal pages; follow the product links | Product names, formats, sizes, the maker's own wording, claims, where it is made, real product photos |
| A PDF catalogue or deck | Read it by pages | The same, plus any numbers with their page |
| A folder of photos or a repo | List it, make a contact sheet (`scripts/contact_sheet.py`) | What the product looks like; what copy exists |
| A voice note or a short brief | Transcribe it with any speech-to-text tool, then ask only for what is missing | The offer, the audience, the feeling |
| An earlier workspace on disk | Read its research and handoff files first | Sourced facts already gathered; what the user disliked |

Always check the disk for earlier work on the same product before researching again.

Out: `00-source/facts.md` (every fact with its source; a "do not state" list), real product photos in
`03-assets/products-source/`, a contact sheet of the photos so you know what the packs look like.

Tooling check now, while there is still other work to do: Node 20.19+ or 22.12+ (Vite 8), Python 3.10+ with
Pillow, OpenCV, NumPy, Playwright, uharfbuzz and fonttools, ffmpeg, `OPENROUTER_API_KEY` set (never
printed: `python -c "import os;print(bool(os.environ.get('OPENROUTER_API_KEY')))"`), and, only if a deploy
is wanted, `netlify status`.

## 2. Brand — the mark, the name, the baseline (inline, 30–45 min, about USD 2.80 on the reference run)

1. Write the logo prompts: one construction per prompt (pieces, symmetry, what the negative space forms),
   ending with the flat black-on-white style block. Model prompts:
   `examples/maison-nadi/01-brand/prompts/`.
2. Generate on the two or three newest image models (`gen_image.py --list`). Contact sheet → pick → a
   second round refining the best idea → pick one and look at it at full size.
3. `trace_mark.py <logo.png> 01-brand --negative --names upper,drop,lower` → `mark-paths.json` and a preview.
   Write `tokens.json` (names and baselines per language, palette, fonts, `mark.accent_pieces`,
   `lockup.pair`).
4. Download an OFL font that covers every script (Readex Pro covers Latin and Arabic) and run
   `make_lockups.py 01-brand --font <font.ttf>` → lockups for every language, light and dark. Render a
   preview sheet and look at it.

Confirm with the user now: the name in each script, the baseline, the languages. This is the last cheap
moment to change them.

## 3. Brief (inline, 20 min)

Fill `templates/BRIEF.template.md`: the viewer and the feeling, honesty rules, brand, the beat table,
routes, the asset tables, caps. Write `02-copy/copy.skeleton.json`: every key the site will read, with
placeholder text in the master language and the fixed logo strings (the example's skeleton is a model; its
keys follow its beats, write your own).

## 4. The build (background agents, about 3 h 20 min on the reference run)

```
copy master ──► one transcreator per language (parallel) ─┐
stills ──► films ─────────────────────────────────────────┼──► integrator ──► QA
engine (against the skeleton) ────────────────────────────┘
```

How to launch it with the Agent tool (the default) or the optional workflow script:
[orchestration.md](orchestration.md).

| Agent file | Default model | Reference run |
|---|---|---|
| `cinematic-copy-master` | inherit (session model) | 263 keys, validator, glossary |
| `cinematic-transcreator` | opus | French and Arabic, each with a list for a native reader |
| `cinematic-stills` | sonnet | 16 stills kept from 38 calls, USD 2.03 |
| `cinematic-films` | sonnet | 3 of 4 films kept from 7 calls, USD 14.11; two video models compared on the hero shot |
| `cinematic-engine` | inherit (session model) | 10 beats, Vite + GSAP + Lenis + Three.js |
| `cinematic-integrator` | opus | 198 screenshots, clean console |
| `cinematic-qa` | opus | 14 defects found and fixed, 330 final frames, 5 contact sheets |

Total on that run: 8 agents, about 2.1 M sub-agent tokens, 752 tool calls. Each further language adds one
transcreator and one more set of screenshots for integration and QA.

## 5. Look at it yourself (15 min)

Read every agent's weak points. Open the contact sheets for every language. Tell the user what was never
seen moving, never read by a native speaker, never run in Safari.

## 6. Deploy (15 min) — only when the user asked for one, and after they confirm

[deploy.md](deploy.md). Say plainly if the page is noindex and carries a "concept preview" line.

## Spend, reference run (measured December 2026)

| | USD |
|---|---|
| Logo, 15 images over two rounds plus two lockup tests | 2.82 |
| Stills, 38 calls | 2.03 |
| Films, 7 calls | 14.11 |
| **Total** | **18.96 (about USD 19)** |

Prices move. Re-measure with the `calls.jsonl` logs that `gen_image.py` and `gen_video.py` write.
