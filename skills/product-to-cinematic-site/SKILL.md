---
name: product-to-cinematic-site
description: >-
  Turns any product source (a website or shop URL, a PDF catalogue, a folder of photos, a repo, a voice
  note, a short brief) into a localized, cinematic, beat-based scroll site with its own logo. Produces a
  sourced facts file with a do-not-state list, an AI-drawn mark traced to separate vector pieces with
  typeset name and baseline lockups in every script, transcreated copy per language, AI stills and films
  on the newest models within a spend cap, a Vite + GSAP + Three.js site with one HTML file per language
  (right-to-left included), visual QA with contact sheets, and an optional Netlify deploy behind a
  confirmation gate. Use when the user asks for a "product to cinematic website", a "cinematic scroll
  site", a "multi-beat scroll experience", a "stunning mini site with beats", a "localized product site in
  Arabic, English and French", a "scroll story for this product", or wants a pitch page that will impress a
  brand owner.
license: MIT
compatibility: >-
  Claude Code with the Agent tool. Node 20.19+ or 22.12+, Python 3.10+ (Pillow, OpenCV, NumPy, Playwright,
  uharfbuzz, fonttools), ffmpeg. OPENROUTER_API_KEY for images and films (about USD 19 on a reference
  run). Optional: Netlify CLI for the deploy. Windows, macOS or Linux.
metadata:
  version: "2.0.0"
  last-verified: "2026-12-07"
---

# Product to Cinematic Site

One product in, from any source; one localized, cinematic, beat-based scroll site out. The orchestrating
session scouts the source, makes the logo and writes the brief itself, then hands the build to seven
agents that share that brief, looks at the result with its own eyes, and deploys only if asked.

A complete fictional example ships in `${CLAUDE_SKILL_DIR}/examples/maison-nadi/`: brief, facts, brand
files, copy in three languages, and the full source of the site, which builds offline with labelled
placeholders.

## What comes out

| # | Output | Folder |
|---|---|---|
| 1 | Facts file: every product and company fact with its source, and a "do not state" list | `00-source/` |
| 2 | Logo: AI-generated mark traced to separate vector pieces; lockups with name and baseline per language, text as outlines | `01-brand/` |
| 3 | Copy: a master and one transcreation per language, same keys, with notes for native readers | `02-copy/` |
| 4 | Stills and films on the newest models, with a manifest and a spend log | `03-assets/` |
| 5 | The site: 8–10 scroll beats, one HTML file per language, fallbacks, form, Open Graph image | `site/` |
| 6 | QA: contact sheets per language, a report that says what nobody saw | `08-qa/` |
| 7 | A live URL, only on request and after confirmation | Netlify |

## Ask only for what is missing, in one message

1. **The product source** (anything: URL, PDF, photos, repo, a paragraph).
2. **The brand name the site carries**, if it differs from the maker's (a distributor, a new house).
3. **The languages**, and which one is served at `/`.
4. **Who must be impressed**, and whether the page is a pitch (noindex, "concept preview" line) or a launch.
5. **A spending cap** for generation. Propose the default: logo USD 3, stills USD 7, films USD 25 (a
   reference run spent about USD 19 in all). A cap of zero is fine: the site builds with labelled
   placeholders.

Everything else has a default. Do not ask about stack, beats or models.

## Defaults

- **Languages:** for Gulf audiences Arabic at `/`, others at `/<code>/`; browser-language redirects on `/`
  only; the visible switch always wins.
- **The logo is the mark + the name + a baseline, in every script the site uses.** The image model draws
  the symbol only; names and baselines are typeset and outlined. Propose a baseline if the user has none,
  and say it is a proposal.
- **Newest image and video models, looked up, not remembered:** `gen_image.py --list` and
  `gen_video.py --list` (free). Agents are told the same. Starting table: [references/models.md](references/models.md).
- **Pilot before spending:** `--dry-run` first, then one asset, then the rest. Every call is logged with
  its cost; `--cap` stops at the cap. Report spend at the end of each phase.
- **Model mix for the agents:** session model for the master copy and the engine; `opus` for
  transcreation, integration and QA; `sonnet` for stills and films.
- **Real products only.** AI makes atmosphere (cloth, light, places, the mark on materials); never a pack,
  a label, a face or a customer. Product shots are the maker's own photos.
- **A pitch is honest about being a pitch:** noindex, one disclosure line in the footer, conditional voice,
  the maker's claims attributed. No invented numbers, clients or approvals.
- **Nothing leaves the machine during the build:** no deploy, no git, no publishing. Deploy is the last
  phase, only when asked, and only after the user confirms.
- 3D is real-time in the browser (Three.js from the mark's own paths). No render farm is needed.

## Phases

Timings and spend per phase: [references/pipeline.md](references/pipeline.md). Read
[references/gotchas.md](references/gotchas.md) before launching the agents.

### 1 — Scout (inline)

Create the project root with the folder contract from `${CLAUDE_SKILL_DIR}/templates/BRIEF.template.md`.
Check the disk for earlier work on the same product and read it before researching again. Read the source,
whatever it is, and write `00-source/facts.md` from `${CLAUDE_SKILL_DIR}/templates/facts.template.md`:
only what the maker publishes, each fact with its source, plus what must not be stated. Copy the real
product photos into `03-assets/products-source/` and look at a contact sheet of them
(`python ${CLAUDE_SKILL_DIR}/scripts/contact_sheet.py 03-assets/products-source --out 08-qa/products.jpg`).
Check tools and keys now (the list is in pipeline.md), so a problem surfaces while there is other work.

### 2 — Brand (inline)

1. Write logo prompts that **describe a construction** (pieces, symmetry, what sits in the gap or the
   negative space) and end with the flat black-on-white style block; one idea per prompt. A logo "that can
   be played with" is one made of few separate pieces. Models:
   `${CLAUDE_SKILL_DIR}/examples/maison-nadi/01-brand/prompts/`.
2. `python ${CLAUDE_SKILL_DIR}/scripts/gen_image.py --list`, then generate on the two or three newest
   models with `--cap`. Look at one contact sheet; refine the best idea in a second round with the first
   image as reference; pick one and look at it at full size.
3. `python ${CLAUDE_SKILL_DIR}/scripts/trace_mark.py <logo.png> 01-brand [--negative] --names upper,drop,lower`
   → `mark-paths.json` and a preview. `--negative` traces enclosed white space as its own piece. Write
   `01-brand/tokens.json` (names and baselines per language, palette, fonts, `mark.accent_pieces`,
   `lockup.pair`); the example's file is the model.
4. Download an OFL font that covers every script (Readex Pro covers Latin and Arabic) and run
   `python ${CLAUDE_SKILL_DIR}/scripts/make_lockups.py 01-brand --font <font.ttf>`. Look at the lockups on
   light and dark, and show the user. **Confirm the name in each script, the baseline and the languages
   now**: changing them later stops every agent.

### 3 — Brief (inline)

Fill the brief template into `00-source/BRIEF.md`. The beat table is the creative heart: one hero object
that the scroll follows, 8–10 beats, light that changes at least twice, and the rules listed in the
template. Then write `02-copy/copy.skeleton.json`: every key the site will read, placeholder text in the
master language, the fixed logo strings. The skeleton is what lets the engine, the copywriters and the
asset agents work at the same time.

### 4 — Build with agents

Default: the **Agent** tool, in waves. For each job, if the subagent of that name is installed use it;
otherwise spawn a general-purpose agent with the task "Read `${CLAUDE_SKILL_DIR}/agents/<name>.md` and
follow it" and the parameters (ROOT, SKILL_DIR, BRAND, languages, caps).

| Wave | Agents (`agents/*.md`) | Starts when |
|---|---|---|
| A | `cinematic-copy-master`, `cinematic-stills`, `cinematic-engine` | brief and skeleton exist |
| B | one `cinematic-transcreator` per language; `cinematic-films` | master copy done; stills done |
| C | `cinematic-integrator` | copy, films and engine done |
| D | `cinematic-qa` | integration done |

Parameters, models and the optional workflow script (for users who asked for a background workflow run):
[references/orchestration.md](references/orchestration.md). Tell the user, at launch, what is being built,
where, the caps, the model mix and the rough time (about three hours for three languages).

### 5 — Look at it yourself

Read each agent's weak points. Run `npm run build` in `site/` once more. Open the contact sheets in
`08-qa/` for every language and send two or three frames to the user. Report what was never watched
moving, never read by a native speaker and never run in Safari: headless browsers render WebGL in
software, so the agents judged stills. Report total spend against the caps.

### 6 — Deploy (only when the user asked, after they confirm)

Show what will go live (only `site/dist/`), where, and whether it is in pitch mode, and wait for a yes.
Then follow [references/deploy.md](references/deploy.md): a stale `NETLIFY_AUTH_TOKEN` cleared, a staged
`dist/` deployed with `--site <id>` and `--no-build` (never `--dir .`), form detection turned on, the live
URL verified. Ask again before attaching a custom domain. No git repository unless asked.

## What always needs a human

- **Watch it move** on a real screen and a real phone. No agent sees motion or frame rate.
- **Safari and iPhone.**
- **A native read** of every language; the copy notes list the lines to check first.
- **The owner's confirmation** of the name in each script, the baseline, and every drafted evocation of
  the product (moods, uses) that did not come from the maker.
- **Label wording visible in real product photos** that the site itself must not state.

## Files in this skill

- `agents/` — the seven agent jobs (copy master, transcreator, stills, films, engine, integrator, QA).
- `templates/BRIEF.template.md`, `templates/facts.template.md` — what the scout fills.
- `scripts/gen_image.py` — OpenRouter image helper: `--list`, reference images, `--cap`, `--dry-run`, a
  call log with costs.
- `scripts/gen_video.py` — OpenRouter video helper: `--list` with frame support, first/last frame,
  capability check, `--cap`, `--dry-run`, `--resume <job_id>`.
- `scripts/trace_mark.py` — logo PNG → separate smooth vector pieces, negative space included.
- `scripts/make_lockups.py` — mark + name + baseline for every language, shaped with HarfBuzz, as outlines.
- `scripts/validate_copy.py` — copy files against the skeleton: keys, ids, emphasis, logo strings,
  French spacing, Arabic digits, control characters.
- `scripts/contact_sheet.py` — images or sampled film frames on one labelled sheet.
- `workflow/cinematic-site.workflow.js` — optional background workflow wiring the same agent files.
- `references/` — [pipeline](references/pipeline.md) (read when planning time and spend),
  [models](references/models.md) (read when choosing models), [orchestration](references/orchestration.md)
  (read at phase 4), [gotchas](references/gotchas.md) (read before phase 4),
  [deploy](references/deploy.md) (read before any deploy).
- `examples/maison-nadi/` — the fictional reference run; `site/` is the source the engine agent reads.
