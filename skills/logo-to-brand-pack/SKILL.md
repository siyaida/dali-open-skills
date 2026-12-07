---
name: logo-to-brand-pack
description: >-
  Turns one logo file into a complete multilingual brand pack, each language in its own files: a traced
  logo and brand kit, copy, an AI image library, a Blender 3D logo with stills and an animated bumper,
  company-profile PDFs, brand films and a static website. Nine agents share one brief and one folder
  contract, a QA agent checks the result, and an optional gated hub delivers it. Use when the user says
  "logo to brand pack", "turn this logo into a full package", "company profile, website and video from a
  logo", "make a 3D logo bumper, a profile, a film and a site from this logo", "the next company of the
  group", or hands over a logo (with or without a voice note or brief) and wants two or more languages.
  Also covers dummy-data runs when the real facts come later ("make dummy data, I'll send the figures
  tomorrow") and the swap when they arrive. Keeps honesty rules for real companies, spending caps and
  local GPU first.
license: MIT
compatibility: >-
  Needs Python 3.10+, Blender 4.2 or later, FFmpeg, Node 18+ and Chromium through Playwright; Windows,
  macOS or Linux, a GPU recommended. Generative models through any of treg, fal, Replicate, Google AI or
  ElevenLabs (keys from the environment). Optional RUNPOD_API_KEY with runpodctl for cloud renders, and
  the Netlify CLI for the gated hub.
metadata:
  version: "2.0.0"
  last-verified: "2026-12-07"
---

# Logo to Brand Pack

One logo in, a finished brand pack out, in two languages by default and more on request. Nine agents do
the work from one brief and one folder contract. You (the orchestrating session) scout the machine,
settle the settings and the spending caps with the user, launch the agents in waves, look at the results
yourself, and build the delivery hub only if the user asks.

Distilled from two real runs, kept as dated measurements: a law firm in Arabic and English with
researched facts (2026-11-17), and a building contractor in French, English and Arabic on dummy data
for a later swap (2026-11-18). The examples use the fictional Qistas Law Firm and Orme Construction.

## What it makes

| # | Deliverable | Folder | Per language |
|---|---|---|---|
| 1 | 3D logo bumper (8 to 9 s, with sound) and 3D stills of the mark and its parts | `04-blender/` | shared |
| 2 | Company profile PDF, screen and print versions | `05-company-profile/` | one file each |
| 3 | Brand film (35 to 45 s) with captions | `06-video/` | one file each |
| 4 | Static website, first language at `/`, the others at `/<lang>/` | `07-website/` | separate pages |
| 5 | Anything else the brief asks for (a voice-note transcript, say) | `00-source/` | |

Supporting outputs: `01-brand/` (traced logo, tokens, fonts with licences), `02-copy/` (research, copy
JSON, film script), `03-ai-images/` (library and manifest), `08-qa/` (evidence and report), and at the
root `README.md` and `OPEN-ITEMS.md`.

## Inputs

Ask only for what is missing, in one message:

1. **The logo.** Vector if it exists. A small JPEG works; the brand agent reconstructs it and says so.
2. **Who the company is**, if the logo does not make it searchable. Or: "the facts come later" (dummy mode).
3. **The languages**, and which one is served at `/`. If the user says "three languages", ask which.
4. **The run settings and spending caps** (phase 2). This is the question worth asking before anything runs.

A voice note or written brief is optional. Without one, the default profile sections apply.

## Defaults

- Each language gets its own PDF, film and pages. Never a mixed-language file.
- Arabic first for Gulf audiences (Arabic at `/`, English at `/en/`); otherwise the user's first language.
- Draft video at 1280×720, one resolution flag to re-render later. 3D stills at master sizes even in a
  720p run: they take seconds and the print PDF needs them.
- Local GPU first. Rent cloud GPUs only when three measured frames extrapolate past about 25 minutes, or
  when the user asks.
- Pilot every paid job once (one image, one clip, one voice take) before a batch.
- Nothing leaves the machine while the agents run: no deploy, no upload, no git. Delivery is phase 7.

## Honesty rules

The company is usually real, and has approved nothing yet.

- Search for it before writing (researched mode). Every fact carries a source URL in `02-copy/research.md`.
- No invented statistics, clients, awards, staff names, licence numbers, years or testimonials. Team pages
  describe roles. No AI portraits presented as staff.
- Drafted wording (tagline, vision, mission) is marked `to_confirm` and listed in `OPEN-ITEMS.md`; the
  delivery message names it.
- AI-generated places are generic. They never sit next to a real address or under a place or project name.
- The logo is never re-typeset. If it was rebuilt from a raster, every report says so.
- Reports say what was looked at, what was checked by script only, and what nobody saw or heard.
- In dummy mode the same rules hold for the placeholder file: identifiers are zeros, phones come from a
  fiction range, no person is named, and the films carry no placeholder fact.

## Workflow

### 1. Scout (you, no agents)

1. Create the project root and copy the logo and any brief material into `00-source/`. Read the logo.
2. Check the machine:
   `python "${CLAUDE_SKILL_DIR}/scripts/scout_tools.py" --root "<root>"`
   It reports Blender, GPU, FFmpeg, Node, Chrome, Python modules, disk space, and which provider keys are
   set (names only, never values).
3. A voice note: transcribe it with a speech-to-text model (see [providers](references/providers.md)),
   keep the original-language transcript, translate it.
4. Researched mode: search for the company once in each of its scripts and note what is public. Dummy
   mode: no research at all.

### 2. Settle settings and caps (confirmation gate)

Agree once with the user, in one message, and wait for an explicit yes before anything paid runs:

- video resolution (1280×720 draft, 1920×1080 or 3840×2160), and stills at master or draft size;
- cloud GPU `auto` / `never` / `always`, its cap in USD and the maximum number of pods;
- the providers allowed, in order of preference;
- spend caps per job: images, video clips, voice, bumper sound (defaults USD 8, 30, 5, 3).

Changing these mid-run costs re-renders. Agents log every paid call and never pass their cap.

### 3. Brief and args

- Fill `${CLAUDE_SKILL_DIR}/templates/BRIEF.template.md` into `<root>/00-source/BRIEF.md`: the client's
  own words, the facts with sources (or the "Data" section in dummy mode), honesty rules, the brand read
  off the logo, language rules, run settings, folder contract, tool rules. Every agent reads it first.
- Fill `${CLAUDE_SKILL_DIR}/templates/args.template.json` into `<root>/00-source/args.json`. Filled
  examples: `examples/qistas/args.json` (two languages, researched) and `examples/orme/args.json` (three
  languages, dummy data).
- Dummy mode: write `00-source/dummy-facts.json` yourself first, following
  [dummy-data](references/dummy-data.md).

### 4. Render the prompts and launch the agents

```bash
python "${CLAUDE_SKILL_DIR}/scripts/render_prompts.py" render "<root>/00-source/args.json" --dry-run
python "${CLAUDE_SKILL_DIR}/scripts/render_prompts.py" render "<root>/00-source/args.json"
python "${CLAUDE_SKILL_DIR}/scripts/render_prompts.py" status "<root>/00-source/args.json"
```

Then spawn the agents with the **Agent** tool, one call per agent, every agent of a wave in one message:

| Wave | Agents | Starts when |
|---|---|---|
| 1 | brand, copy | the brief and prompts exist |
| 2 | images, stills | brand and copy reported |
| 3 | bumper; profile, website | stills reported; images and stills reported |
| 4 | film | images and bumper reported |
| 5 | qa | all eight reported |

Each call is `subagent_type: "general-purpose"` with the prompt "Read the file
`<root>/00-source/prompts/<role>.md` and follow it exactly." Each agent writes `<root>/_reports/<role>.json`;
`status` lists what can start next. An agent that dies leaves no report: re-render with
`--resume <role>="what already exists"` and launch it again, so nothing is paid for twice.

If the install has a Workflow tool and the user asked for a workflow run,
`${CLAUDE_SKILL_DIR}/workflow/brand-pack.workflow.js` launches the same agents from the same prompt files.
It is optional; the Agent route above is the default. Details, model choice, permission allowlist and
failure handling: [orchestration](references/orchestration.md).

### 5. Look at it yourself

1. Read every report's `weak_points`.
2. Open four pictures: the bumper end card, one profile contact sheet, one film contact sheet, one home
   page screenshot. Fix or re-run what is wrong.
3. A `<name>.new.pdf` means a viewer held the file: ask the user to close it, then swap. Never close
   their application.
4. Total the spend: `python "${CLAUDE_SKILL_DIR}/scripts/spend_report.py" "<root>"`.
5. Report to the user: what is done and where, what needs them, what needs the client, what differs from
   what you said earlier, and the spend against the caps.

### 6. When the real data arrives (dummy mode)

Swap the placeholder file for the real one with `scripts/data_swap.py` (dry run first), reword what
counts things, rebuild the profile and the website, and prove no placeholder value survived. The films
and bumper are not touched. Steps: [dummy-data](references/dummy-data.md).

### 7. Gated delivery hub (only when the user asks)

One private link: a sign-in page with both logos, one page with every deliverable, the website under
`/website/`, and the real files behind a second code.

1. Copy `${CLAUDE_SKILL_DIR}/template/hub/` to `<root>/09-hub/` and fill `hub.config.json`.
2. Ask the user to set `HUB_VIEW_CODE` (and optionally `HUB_DOWNLOAD_CODE`) in the environment or a
   gitignored `09-hub/.env`. Never echo them; give codes in chat only.
3. `python build.py --dry-run`, then `python build.py`, then `node tools/test_gate.mjs _deploy`.
4. Screenshot the sign-in page and the hub in every language and both themes, and look at them.
5. **Deploy only after the user confirms**, from `_deploy/` with an explicit `--site`, a draft first,
   then `tools/check_live.py` before anyone gets the link.

Gate design, the deploy commands and the Netlify traps: [hub-gate](references/hub-gate.md).

### 8. Repository (optional)

A private repository in the project root, created before the first hub deploy, only if the user wants
one, and pushed only after they confirm. Keep out frame sequences, AI originals, QA screenshots,
`_work/`, `09-hub/_deploy/`, `.gate-salt`, `.env` and raw voice notes. See [hub-gate](references/hub-gate.md).

## What always needs a human

- **Watch and listen.** No agent hears audio or sees motion; films and the bumper are checked by
  transcription, loudness, pitch and still frames. Ask the user to check pronunciation of the name in
  each language and whether the music fits.
- **A native read** of every language.
- **Client confirmation** of `OPEN-ITEMS.md` (56 items in the first real run): drafted wording, weakly
  sourced services, hours and extra phone numbers, FAQ answers in a regulated field, the 3D reading of
  the logo.
- **The designer's vector logo**, if one exists, to replace a reconstruction.
- **A print proof.** The print PDFs are RGB with bleed, no crop marks, not PDF/X.
- Browsers other than Chromium, a real phone, and where the contact form sends.

## What it costs (two real runs)

| | Run A, 2026-11-17, AR + EN | Run B, 2026-11-18, FR + EN + AR, dummy data |
|---|---|---|
| Generative models | USD 5.78 | USD 5.53 |
| Cloud GPU | USD 0 (720p bumper local, about 10 min) | USD 0 (local) |
| Agents | about 780k subagent tokens, 284 tool calls | about 4.4M subagent tokens, 1,792 tool calls |
| Wall clock | about 5 h, one resumed agent | 5 h 37 min, no restarts |
| Output | 2 × 20-page PDFs, 2 films, 42 web pages | 3 × 24-page PDFs, 3 films, 48 web pages, 3.1 GB on disk |

Prices were the providers' prices on those dates. A third language costs little in model spend (the
clips are shared) but a lot of agent tokens. A 4K bumper was estimated at about USD 1.50 on two rented
RTX 4090-class pods (not measured).

## Files in this skill

- `prompts/` the nine agent prompts plus `_shared.md`, filled by `scripts/render_prompts.py`.
- `scripts/` `scout_tools.py`, `render_prompts.py`, `check_copy_keys.py`, `honesty_sweep.py`,
  `spend_report.py`, `data_swap.py`. Standard library, each with `--help`.
- `templates/` the brief and `args.json` templates.
- `template/hub/` the gated delivery hub: builder, edge gate, assets, offline tests ([its README](template/hub/README.md)).
- `workflow/brand-pack.workflow.js` the optional Workflow launcher.
- `examples/qistas/` a researched two-language run (inputs and trimmed outputs);
  `examples/orme/` a three-language dummy-data run with its swap.

## References

- [orchestration](references/orchestration.md): read this before launching the first agent, and when one
  fails, stalls or must re-run.
- [pipeline](references/pipeline.md): read this when you plan a run (time, spend, what to look at per
  agent) or an agent's output looks thin.
- [providers](references/providers.md): read this when you pick a model, a provider is missing, or a
  call fails and you need the fallback.
- [gotchas](references/gotchas.md): read this before launch; every trap from the real runs, with its
  reason.
- [blender](references/blender.md): read this when you check the stills or bumper work, or before
  renting GPUs.
- [dummy-data](references/dummy-data.md): read this when the facts come later, and when they arrive.
- [hub-gate](references/hub-gate.md): read this when the user asks to publish the pack.

Related skills, if installed: `blender-brand-film` (richer Blender and Runpod notes, which the 3D agents
read when present) and `treg` (catalog search and prices).
