# {{COMPANY_EN}}: delivery brief (single source of truth for every agent)

<!-- Copy to <root>/00-source/BRIEF.md and replace every {{PLACEHOLDER}}. Delete these comments.
     Every agent reads this file first, so anything that must hold across all nine agents goes here.
     Filled examples: examples/qistas/00-source/BRIEF.md (researched facts). -->

Root folder: `{{ROOT}}` (always quote paths; real roots often contain spaces).

## What the client asked for
{{N}} deliverables for **{{COMPANY_EN}} / {{COMPANY_LOCAL}}**, in **{{LANGUAGES}}, each language in its own files** (never a mixed-language PDF or film):

1. A **3D logo bumper** rendered in Blender, plus other Blender-rendered brand elements.
2. A **company profile** (PDF, one file per language).
3. A **brand film** (one file per language).
4. A **website**: strong copy, tasteful effects, AI-generated and Blender-generated imagery. {{LANG_1}} at `/`, {{LANG_2}} at `/{{lang2}}/`{{, LANG_3 at /lang3/}}.
5. {{ANY_OTHER, e.g. the transcript of the client's voice note}}

## The client's own words
<!-- Paste the request verbatim. For a voice note: the transcript in its original language, then a translation.
     Then say what it means in plain terms. -->
> {{VERBATIM_REQUEST_OR_TRANSCRIPT}}

### Translation
> {{TRANSLATION_IF_NEEDED}}

### What this means
- Profile sections, in this order: **{{SECTIONS, e.g. Cover · About us · Vision & Mission · Values · Services · Why us · Team · Contact · Location (HQ)}}**.
- {{GROUP? If this company is the first of a group, say so: the profile must be a reusable layout system (swap logo, tokens and content).}}
- Imagery must be licence-clean: our own AI-generated and Blender-rendered images; no scraped photos.

<!-- Use ONE of the two sections below and delete the other. -->

## Verified public facts ({{SOURCES}}, checked {{DATE}}). Verify and extend, never invent
<!-- Researched-facts mode. Search for the company BEFORE writing this. List leads the copy agent should read. -->
- Name: **{{COMPANY_LOCAL}} / {{COMPANY_EN}}** (source: {{URL}}).
- {{What it is, where it is headquartered, founding year, each with its source}}.
- Stated services: {{LIST}} (source: {{URL}}).
- Public line or slogan, if any: {{LINE}} (source: {{URL}}).
- Public contact seen: {{EMAIL}}, {{PHONES}}, {{DOMAIN}}.
- Unconfirmed but relevant: {{e.g. a second phone number on a directory listing; do not print, open item}}.

## Data (dummy-data mode)
<!-- Use when the user supplies the real facts later. Write 00-source/dummy-facts.json yourself before launch
     (model: examples/orme/00-source/dummy-facts.json) and set "data": {"mode": "dummy"} in args.json. -->
- The company's real data arrives later. **Do no research about the company.**
- Every company fact comes from `00-source/dummy-facts.json`. Use the values as written; invent nothing beyond them.
- Keep every fact in data files (copy JSON, a company config), never typed into a template, a page or a script, so the real data can replace the dummy data and the builds are simply re-run.
- The copy agent writes `02-copy/facts-map.json`: each dummy value, the copy keys that print it, and the wording that counts something ("four trades") under `derived`.
- The films and the bumper carry **no** dummy value: the end card is the logo and the tagline only.
- Identifiers are zeros, phone numbers come from a range reserved for fiction, no person is named, project cards are drawings or renders, never AI photographs. Hide map links until the address is real.

## Honesty rules (hard)
- Only state facts that appear on the company's own public pages or in the section above. Record every fact with its source URL in `02-copy/research.md` (researched mode).
- **No invented** statistics, project or case counts, awards, client names, staff names, licence numbers, years of experience or testimonials.
- Team: describe the team by role and group. Do not invent people. No AI portraits presented as staff.
- Invented places: AI skylines, streets and interiors are generic. Never caption them as a real place and never put them next to an address, a city or office line, or under a project title.
- Anything unconfirmed goes in `OPEN-ITEMS.md` at the root (append, one line each, naming the file it affects) and in the copy JSON under a `to_confirm` key. Never show a visible "TBD" in a finished design; write around it.
- {{Regulated field, e.g. law, medicine, finance: confident, precise, no guarantees of outcomes; FAQ answers are general. Delete if not relevant.}}
- Say what you did not see or hear. Nobody in this pipeline can listen to audio or watch motion; reports say so.

## Brand (read off the supplied logo `{{LOGO_FILE}}`)
- Background: {{BASE COLOUR ≈ #HEX, texture}}.
- Accent: {{ACCENT or GRADIENT ≈ #HEX → #HEX}}.
- Motif: {{lines, shapes or patterns on the supplied artwork, or "none"}}.
- Logo: {{the mark and its separable parts; the wordmark lines and their scripts}}. Supplied as {{vector | raster W×H px}}.
- Feel: {{three words}}. Avoid: {{colours or clichés to avoid}}.
- The logo is never redrawn loosely or re-typeset. Everyone uses the traced assets in `01-brand/`.

## Language rules
- Audience: {{who}}. **{{LANG_1}} first**: the website serves {{LANG_1}} at `/`, {{LANG_2}} at `/{{lang2}}/`.
- {{LANG_1}} copy: {{register, e.g. Modern Standard Arabic, formal business register, no diacritics except where needed, one digit style throughout}}.
- {{LANG_2}} copy: {{e.g. British spelling}}, written natively, not a translation that reads like one.

## Run settings
<!-- Agreed with the user BEFORE launch. The same values are in args.json; render_prompts.py copies them into every prompt. -->
- Video (bumper, films): {{1280x720 | 1920x1080 | 3840x2160}}, {{30}} fps. Video only: stills follow the next line.
- 3D stills: {{master sizes (default) | draft at video size}}.
- Cloud GPU: {{auto: only if the local estimate passes 25 min | never | always}}; cloud cap USD {{N}}.
- Spend caps: images USD {{8}}, video clips USD {{30}}, voice USD {{5}}, bumper sound USD {{3}}.

## Folder contract (write only inside your own folder unless told otherwise)
```
00-source/           inputs, this brief, args.json, prompts/
01-brand/            logo assets (SVG, PNG with alpha), tokens.json, tokens.css, fonts/ (with licences)
02-copy/             research.md, copy.<lang>.json per language, copy-deck.md, video-script.md
03-ai-images/        generated images + manifest.json
04-blender/          scripts, .blend, renders/ (stills with alpha), bumper/
05-company-profile/  <Name>-Company-Profile-<LANG>.pdf per language + source
06-video/            <Name>-Brand-Film-<LANG>.mp4 per language + web/ + source
07-website/          the site ({{LANG_1}} at /, others at /<lang>/)
08-qa/               screenshots + QA-REPORT.md
09-hub/              gated delivery hub (added after the agents, only if the user asks)
_reports/            one <role>.json per agent
OPEN-ITEMS.md        things the client must confirm
README.md            delivery index (written by the QA agent)
```

## Tool rules
- Generative models: {{PROVIDERS in order, e.g. treg first, then fal; ElevenLabs direct for voice}}. Keys are in the environment; never print them. Read `references/providers.md` in the skill for the model per job. Log every paid call to `<your folder>/_work/spend.jsonl`.
- Local tools available: {{from scout_tools.py: Blender version and path, GPU, ffmpeg, Python modules, Node, Chrome}}.
- Do **not** deploy, publish, upload, post, send, or run any git command (not even read-only). Local files only.
- Do not write outside `{{ROOT}}`; scratch files go in your own folder under `_work/`.
