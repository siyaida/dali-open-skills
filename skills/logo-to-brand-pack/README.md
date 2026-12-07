# Logo to Brand Pack

> One logo file goes in; a 3D logo bumper, company-profile PDFs, brand films and a website come out, each language in its own files.

A new company often has a logo and nothing else. This skill has Claude run nine agents from one brief:
they trace the logo, write the copy in every language, generate an image library, build the logo in
Blender, and produce the profile, the films and the site, then a QA agent checks it all. It carries the
method and the traps of two real runs, including how to keep a real company's pack honest and how to
build on placeholder data that one script swaps out later.

## What you get

| Output | Where |
|---|---|
| Traced logo (SVG, 4096 px PNGs, favicons), colour and type tokens, OFL fonts with licences | `01-brand/` |
| Copy in every language with identical keys, sourced research, film script | `02-copy/` |
| An AI image library with a manifest and alt text written from each picture | `03-ai-images/` |
| A Blender 3D logo, transparent stills, and an 8 to 9 s animated bumper with sound | `04-blender/` |
| Company profile PDFs, screen and print, one per language | `05-company-profile/` |
| Brand films (35 to 45 s) with captions, one per language | `06-video/` |
| A static website, first language at `/`, the others at `/<lang>/` | `07-website/` |
| QA evidence, a report, the list of things the client must confirm | `08-qa/`, `OPEN-ITEMS.md` |
| Optional: a gated delivery hub with a preview code and a separate download code | `09-hub/` |

## Example

> "Here is the Orme Construction logo. Brand pack in French, English and Arabic, French at the root. The
> real figures come next week, so use dummy data. Keep it under USD 40."

Claude checks the machine, confirms the settings and caps with you, writes a placeholder facts file
(zeroed identifiers, fiction-range phone numbers, no named people), renders nine prompts and launches the
agents in five waves. About five hours later you get three profiles, three films, a three-language site
and a bumper, with every placeholder fact traceable. When the real data arrives, one swap and two
rebuilds finish the job. See `examples/orme/` and, for a researched two-language run, `examples/qistas/`.

## Requirements

- Python 3.10+, Blender 4.2 or later, FFmpeg, Node 18+, Chromium through Playwright. A local GPU is
  strongly recommended. Windows, macOS or Linux.
- At least one generative provider: treg, fal (`FAL_KEY`), Replicate (`REPLICATE_API_TOKEN`), Google AI
  (`GEMINI_API_KEY`) or ElevenLabs (`ELEVENLABS_API_KEY`). Keys come from the environment and are never
  printed.
- Optional: `RUNPOD_API_KEY` and `runpodctl` for cloud renders; the Netlify CLI and a Netlify account
  for the hub.
- Cost measured on two runs in November 2026: USD 5.78 and USD 5.53 of generative models, USD 0 of
  cloud GPU. You set a cap per job before anything paid runs.
- Time: about five to six hours of agent work per pack, plus your review.

## Install

```
/plugin install brand-and-media@dali-open-skills
```

Or copy `skills/logo-to-brand-pack` to `~/.claude/skills/`.

## How it works

```
1 scout the machine and the company      -> scout_tools.py, one search (none in dummy mode)
2 settle settings and spending caps      -> you confirm before anything paid runs
3 brief + args.json                      -> the single source of truth for every agent
4 render prompts, launch agents in waves -> brand+copy, images+stills, bumper, profile+website, film, qa
5 look at the results, total the spend   -> spend_report.py
6 (dummy mode) swap in the real data     -> data_swap.py, rebuild profile and site
7 (on request) build and deploy the hub  -> build.py, offline gate test, deploy only after you confirm
```

The agents are plain Agent-tool calls that each read one rendered prompt file. A Workflow script is
included as an optional accelerator.

## Gotchas it already knows

- An agent that dies leaves no report and nothing else notices; `render_prompts.py status` catches it,
  and a resume note stops you paying twice.
- Never accept an AI re-render of lettering; the mark only, after registration and a difference check.
- Music models ignore the key you ask for, and nobody in the pipeline can hear: measure pitch, transcribe
  every voice take.
- Raised polished metal reads differently by camera angle; the stills agent writes a safe-angle range
  the bumper keeps to.
- Generated places never sit next to a real address, and headings that count things ("six trades") are
  copy, not data, so the swap flags them for a human.
- Playwright's bundled Chromium plays no H.264: ship WebM beside every MP4.
- The Netlify CLI uploads whatever is in the folder and ignores `.gitignore`, a stale token overrides
  your login, and a deploy without `--site` can land on another project.
- At 720p a local GPU beats renting pods; measure three frames before you rent.

## Limits

- No agent hears audio or watches motion. You review the films and bumper by eye and ear.
- The print PDFs are RGB with bleed, not PDF/X; get a print proof.
- It does not deploy, push or send anything without your confirmation, and the hub's view level cannot
  stop a screen recording.
- A rebuilt raster logo is a reconstruction; ask for the designer's vector file.
- Model names were verified on 2026-12-07 and will change; check `references/providers.md` before a run.

## Origin

Distilled from two real production runs in November 2026 (a law firm and a building contractor).
The examples use fictional brands: Qistas Law Firm, Orme Construction and the studio Lumora.
