---
name: promo-video-pack
description: >-
  Turns a YouTube style reference plus a code repo into a bilingual, multi-format launch video
  pack. Analyses the reference's beats and look, scans the repo and live site for the real
  logo, colours, fonts and copy, scaffolds a Remotion project, then works in approval gates:
  mockup, real-asset cut, a hero cut with Seedance motion and an ElevenLabs score, five to seven
  distinct creative vibes, and finally every vibe in two languages and three aspect ratios.
  AI video is used only to animate real images and make plates, never for UI or text. A pack
  switch regenerates a fresh batch from new images. Use when the user says "promo video from
  this YouTube reference", "launch video pack from my repo", "make vibes of a launch video",
  "promovid this", or "video pack with Seedance and ElevenLabs".
license: MIT
compatibility: >-
  Needs Node.js LTS, Python 3.10+, git, ffmpeg/ffprobe and yt-dlp (with deno for YouTube).
  Remotion 4 (free for individuals and teams up to 3; larger companies need a Remotion
  Company License). Optional paid keys ARK_API_KEY (BytePlus Seedance) and ELEVENLABS_API_KEY.
  Windows, macOS or Linux.
metadata:
  version: "2.0.0"
  last-verified: "2026-12-07"
---

# Promo Video Pack

Turn a **YouTube reference** (the style) and a **repo** (the brand) into a full launch pack:
several creative vibes, each in two languages and three aspect ratios. **Remotion** renders all
type and UI pixel-crisp; **Seedance** only animates real brand images and makes atmospheric
plates; **ElevenLabs** scores each vibe. The worked example is Lumora, a fictional AI product
studio (`lumora.example`).

## Inputs

1. A reference video URL (YouTube or anything yt-dlp supports) or a local file. It defines
   style only: beats, pacing, palette, motion, typography feel. Its footage, music and edit are
   never reused.
2. A repo (GitHub, GitLab, or a local path): logo/mark SVG, colour tokens, fonts, real copy,
   and the live site URL if it has one.

## Phase 0 - Intake and setup

- Confirm both inputs, the brand's market, and the two locales (Arabic-first markets: Arabic
  primary). Pick a workspace folder, e.g. `<repo-name>-promo/`.
- Run `python ${CLAUDE_SKILL_DIR}/scripts/preflight.py --workspace <dir>`. Install what is
  missing with the commands it prints (`references/06-install.md`).
- Check the Remotion licence fits the user's organisation size (`references/01-scaffold.md`).
- Create `.env` (keys) and `.gitignore` (`.env`, `node_modules/`, `out/`, `ref/`,
  `*.state.json`). If keys are missing, ask; never invent them, never ask the user to paste
  them in chat.

## Phase 1 - Reference analysis

`python ${CLAUDE_SKILL_DIR}/scripts/analyze_reference.py <url-or-file> --out ref` downloads
(max 1080p), probes duration/fps/aspect, detects cuts, extracts one frame per second and builds
`ref/contact.jpg`. Read the contact sheet and a few frames, then write a **style brief**:
timestamped beats, palette (hex), motion vocabulary, type feel, pacing (average shot length
from `analysis.json`), the opening hook, the call-to-action pattern, the aspect ratio.

## Phase 2 - Repo and brand scan

Clone the repo (`references/06-install.md` for private repos). Extract the mark as SVG, colour
tokens (`tailwind.config.*`, CSS variables), font families, taglines and real copy. If there is
a live site, fetch it for marketing imagery URLs and copy. Write a **brand brief**: colours,
fonts, mark, voice, image inventory. Note anything you could not find instead of inventing it.

## Phase 3 - Scaffold the Remotion project

Build the tree in `references/01-scaffold.md`: `theme.ts`, `fonts.ts`, `copy.ts` (every string
`{en, ar}`), `pack.ts` (asset batch switch), `Media.tsx` (single asset choke point),
`Root.tsx` (compositions generated from VIBES x LOCALES x ASPECTS).

## Phase 4 - Gate 1: mockup

One composition matching the reference's beat structure, with placeholder UI in the brand
palette and no real assets. Render it (`npx remotion render`). **Show the user.**

## Phase 5 - Gate 2: real-asset cut

Swap in the real mark (traced into a component), real imagery, real copy. Render. **Show the
user.**

## Phase 6 - Gate 3: the hero cut (paid)

1. Ask the user for a **spending cap**. Write `jobs.json` from `assets/jobs.example.json`
   (image-to-video on real product/brand images, one plate, one music track) and fill its
   `pricing` from the provider price pages if known.
2. `python ${CLAUDE_SKILL_DIR}/scripts/gen_assets.py jobs.json` prints the plan and estimate
   (dry run). Then `--run --max-usd N`. It journals task ids, so re-runs never re-bill.
   Payloads and rules: `references/02-seedance.md`, `references/03-elevenlabs.md`.
3. Composite the clips, plate and score into the hero composition. Render. **Show the user**
   with the spend so far. This is the "wow" deliverable.

## Phase 7 - The vibes

Build 5-7 distinct vibes from `references/04-vibes.md` (Hype, Elegant, Pulse, Reveal,
Editorial, Origin, Cyber), each with its own beats, track and assets where needed. Add their
music jobs to `jobs.json` and run them under the same cap. Spot-check with `npx remotion still`.

## Phase 8 - Gate 4: bilingual x multi-format

Make every composition locale-aware (copy, fonts, RTL text only) and aspect-aware (16:9, 9:16,
1:1). Render the matrix into `out/launch-pack/<aspect>/<LOCALE>/<Brand>-<Vibe>.mp4` as one
background job, then verify every file (audio stream, dimensions, plausible size). Add a README
index and per-vibe caption files. **Show the user** and report total spend.

## Regenerating with a new asset batch (v2, v3 ...)

1. Curate the new images and clips into `public/showcase-vN/` and `public/clips-vN/` with the
   **same basenames** as v1.
2. Flip `PACK` in `pack.ts` to `'vN'`; render into `out/launch-pack-vN/`.
3. Both packs coexist. If the user names an aesthetic for the batch, curate to it.

## Operating rules

- Long renders and polls run in the background; never block on them.
- Render the full matrix only after the hero cut is approved; `remotion still` first.
- AI video cannot keep UI or text crisp: Seedance does motion and plates only.
- No real person's likeness or voice without consent; no photorealistic minors.
- Never fabricate keys, repo paths or brand facts. Ask.

## References

- `references/01-scaffold.md` - Remotion 4 install, licence, filesystem, key file templates; read in Phase 3.
- `references/02-seedance.md` - ModelArk Seedance payloads, first-frame vs reference, face rule; read before Phase 6.
- `references/03-elevenlabs.md` - Music API (always send model_id), optional VO; read before Phase 6.
- `references/04-vibes.md` - the seven-vibe library and how to build one; read in Phase 7.
- `references/05-gotchas.md` - tooling, Remotion, RTL, render-matrix lessons; skim before Phase 3.
- `references/06-install.md` - cross-platform install table and private-repo cloning; read in Phase 0.
