# Repo to Presentation

> A code repository goes in; a fact-checked slide deck comes out as Marp, Slidev, reveal.js or a PowerPoint file you can actually edit.

Slides generated from a repo tend to fail in two ways: they invent numbers and benefits the code
never showed, or they arrive as a PowerPoint made of screenshots that nobody can change. This
skill scans the repo into an outline built only from what it can prove, marks the rest for a
human, and renders PowerPoint as native text boxes, tables and connectors, checked slide by slide.

## What you get

| Output | What it is |
|---|---|
| `outline.json` | Facts from README, manifests, file tree and git history as typed slides, with `todo` marks where a human must decide |
| `deck.pptx` | Native, editable PowerPoint: text, tables, glued diagram arrows, speaker notes with sources; Arabic set right-to-left |
| Marp / Slidev / reveal.js | Markdown or HTML decks from the same outline, with verified build commands |
| Editability report | Fails any slide that is a full-slide picture; lists fonts the recipient needs |
| Contact sheet | All slides on one image for a visual check, plus a reviewer agent's findings |

## Example

You say: *"Make an onboarding deck for the Fieldnote repo, PowerPoint, with one Arabic slide."*

Claude clones the repo, runs the scan (8 slides, 2 marked `todo`: the problem in the team's
words and the data flow), asks the platform lead for those two, renders `deck.pptx` with 60 native
shapes and 0 pictures, confirms it passes the editability check, renders every slide to PNG and
looks at each one, then hands over the deck, the outline and a list of sources.
The fictional result is in `examples/fieldnote-outline.json` and `examples/fieldnote.marp.md`.

## Requirements

- git and Python 3.10+; `pip install python-pptx==1.0.2` for PowerPoint output.
- Optional: Node 18+ for Marp (`@marp-team/marp-cli` 4.5.1), Node 22.22+ and `playwright-chromium`
  for Slidev (`@slidev/cli` 53.2.1), reveal.js 6.0.2 from a CDN, GitHub CLI for star counts,
  Pillow for contact sheets, fontTools for variable fonts, desktop PowerPoint (Windows) or
  LibreOffice to render slides to images.
- No paid APIs. Time: 15-45 minutes per deck, most of it filling the human `todo` slides.

## Install

```
/plugin install web-builds@dali-open-skills
```

Manual: copy `skills/repo-to-presentation` to `~/.claude/skills/`.

## How it works

```
1 Clone        git clone --filter=blob:none (history kept, light download)
2 Scan         repo_outline.py -> outline.json; optional parallel Agents for architecture, narrative, code
3 Edit         resolve every todo with a source or the user; no invented metrics
4 Render       outline_to_pptx.py + check_pptx_editable.py, or Marp / Slidev / reveal.js
5 Fonts        static instances + PowerPoint embedding, only for brand fonts
6 Look         render to PNG, contact sheet, deck-reviewer agent, fix, repeat
7 Deliver      local files; publishing only after an explicit yes
```

## Gotchas it already knows

- `marp --pptx` and `slidev export --format pptx` give one image per slide; only their `-editable` modes are candidates, and the checker decides.
- A 1280x720 layout maps to PowerPoint at exactly 9525 EMU per pixel; font points are px x 0.75.
- python-pptx shapes inherit a theme shadow, and `fill.transparency` silently does nothing.
- Arabic needs `rtl="1"`, right alignment, a complex-script font and zero letter-spacing.
- Generated PPTX has no autolayout; text is measured and shrunk to fit, with warnings.
- Google Fonts serves one variable file for every weight; static instances must be cut and renamed.
- Fonts written into a PPTX by hand show as "embedded" but render as a fallback; let PowerPoint embed.
- A diagram is drawn only from components the repo shows, never from a guess.

## Limits

- It does not know the audience's problem, the impact or the roadmap; it asks.
- The PPTX archetypes are deliberately simple (cover, section, bullets, stats, table, code,
  diagram, closing); richer layouts are added per deck in the same style.
- Font embedding is automated only on Windows with desktop PowerPoint.
- It does not upload or publish decks unless you ask and confirm the destination.

## Origin

Distilled from real deck builds, including HTML decks converted to editable PowerPoint for
clients. Examples use the fictional brand Fieldnote; the smoke test used the public
`sindresorhus/pretty-bytes` repo.
