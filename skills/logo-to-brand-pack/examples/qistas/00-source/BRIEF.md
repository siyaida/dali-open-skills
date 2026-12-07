# Qistas Law Firm: delivery brief (single source of truth for every agent)

> Example. Qistas Law Firm is a fictional company invented for this repository. Every "source" below
> points at the reserved `.example` domain to show the format of a researched-facts brief.

Root folder: `/projects/qistas-brand-pack` (always quote paths; real roots often contain spaces).

## What the client asked for
Five deliverables for **Qistas Law Firm / قسطاس للمحاماة**, all in **Arabic and English, kept in separate files** (never a mixed-language PDF or film):

1. A **3D logo bumper** rendered in Blender, plus other Blender-rendered brand elements.
2. A **company profile** (PDF, one Arabic file and one English file).
3. A **brand film** (one file per language).
4. A **website**: strong copy, tasteful effects, AI-generated and Blender-generated imagery. Arabic at `/`, English at `/en/`.
5. The **transcript** of the client's voice note, with a translation.

## The client's own words
> [In a real project, the voice-note transcript goes here verbatim in its original language. This example has none.]

### What this means
- Profile sections, in this order: **Cover · About us · Vision & Mission · Values · Services · Why us · Team · Contact · Location (HQ)**.
- Qistas may be the first of several firms in a group, so the profile is a **reusable layout system**: swap logo, colour tokens and content to get the next firm's profile.
- Imagery must be licence-clean: our own AI-generated and Blender-rendered images; no scraped photos.

## Verified public facts (company website and one directory listing, checked 2026-12-01). Verify and extend, never invent
- Name: **قسطاس للمحاماة / Qistas Law Firm** (source: https://qistas.example/about).
- Commercial law firm, head office in a Gulf city, **founded 2019** (source: https://qistas.example/about).
- Stated practice areas: **company formation and governance**, **commercial contracts**, **commercial arbitration and dispute settlement** (sources: https://qistas.example/practice; arbitration also on a directory listing).
- Public line: «قانون الأعمال، بوضوح.» / "Business law, clearly." (source: site footer).
- Public contact: `hello@qistas.example`, `+1 555 0101`, website `qistas.example`.
- Works in Arabic and English (source: https://qistas.example/about).
- Unconfirmed: a second phone number on a directory listing (do not print; open item).

## Honesty rules (hard)
- Only state facts that appear on the firm's own pages or in the list above. Record every fact with its source URL in `02-copy/research.md`.
- **No invented** statistics, case counts, awards, client names, lawyer names, licence numbers, years of experience or testimonials.
- Team: describe the team by role and practice group. Do not invent people. No AI portraits presented as staff.
- Invented places: AI skylines, streets and interiors are generic. Never caption them as a real place and never put them next to the address.
- Anything unconfirmed goes in `OPEN-ITEMS.md` (append, one line each, with the file it affects) and is marked in the copy JSON under a `to_confirm` key. Never show a visible "TBD" in a finished design; write around it.
- Regulated profession: confident, precise, no guarantees of outcomes; FAQ answers are general and carry a not-legal-advice note.
- Say what you did not see or hear. Nobody in this pipeline can listen to audio or watch motion.

## Brand (from the supplied logo `00-source/qistas-logo.svg`)
- Background: deep green **#14352B**, flat.
- Accent: brushed brass **#B8934A**; light: stone **#ECE7DD** (the finial and LAW FIRM).
- Motif: the thin ring around the balance. Derive a line motif from it and say it is derived.
- Logo: a balance (post with a diamond finial, a straight beam, two pans on three cords each) inside a ring; wordmark «قسطاس» over QISTAS, with LAW FIRM below. The wordmark is live text in the SVG: outline it with the named fonts, or flag it.
- Feel: measured, exact, quiet. Avoid: gavels, gold glitter, blue.
- The logo artwork must never be redrawn loosely or re-typeset. Use the assets in `01-brand/`.

## Language rules
- Gulf audience: **Arabic first**. The website serves Arabic at `/` (right to left) and English at `/en/`.
- Arabic: Modern Standard Arabic, formal business register, no tashkeel except where needed, Western digits used consistently.
- English: British spelling, written natively, not a translation that reads like one.

## Render settings for this run
- Video (bumper, films): **1280 × 720, 30 fps** (draft; re-render later from the same scripts).
- 3D stills: **master sizes**.
- Cloud GPU: **auto** (only if three measured local frames extrapolate past about 25 minutes); Runpod cap USD 5, two pods.
- Spend caps: images USD 8, video clips USD 30, voice USD 5, bumper sound USD 3. Total cap for the run agreed with the user: USD 50.

## Folder contract (write only inside your own folder unless told otherwise)
```
00-source/           inputs, this brief, args.json, prompts/
01-brand/            logo assets (SVG, PNG with alpha), tokens.json, tokens.css, fonts/ (with licences)
02-copy/             research.md, copy.ar.json, copy.en.json, copy-deck.md, video-script.md
03-ai-images/        generated images + manifest.json
04-blender/          scripts, .blend, renders/ (stills with alpha), bumper/
05-company-profile/  Qistas-Company-Profile-AR.pdf, Qistas-Company-Profile-EN.pdf + source
06-video/            Qistas-Brand-Film-AR.mp4, Qistas-Brand-Film-EN.mp4 + source, web/
07-website/          the site (Arabic at /, English at /en/)
08-qa/               screenshots + QA-REPORT.md
_reports/            one JSON report per agent
OPEN-ITEMS.md        things the client must confirm
README.md            delivery index (written by the QA agent)
```

## Tool rules
- Generative models: treg first, then fal; ElevenLabs direct for voice and sound effects. Keys are in the environment. Read `references/providers.md` in the skill for the model per job. Log every paid call to `<your folder>/_work/spend.jsonl`.
- Research: the WebSearch and WebFetch tools.
- Local tools (from `scripts/scout_tools.py`): Blender 5.3, an NVIDIA GPU with 8 GB, ffmpeg, Python 3.12 with playwright, Pillow, numpy, opencv, fontTools, PyMuPDF, jinja2, shapely; Node 22; Google Chrome.
- Do **not** deploy, publish, upload, push or run any git command. Local files only.
- Do not write outside the root folder (scratch files go in your own folder under `_work/`).
