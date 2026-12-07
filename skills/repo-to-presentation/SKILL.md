---
name: repo-to-presentation
description: >-
  Turns a code repository into a presentation built only from facts in the repo - a scan script
  writes a slide outline (JSON) from the README, manifests, file tree and git history, marks
  what needs a human, then renders it as Marp, Slidev, reveal.js or a natively editable
  PowerPoint deck (real text boxes, tables and connectors, never screenshots), followed by a
  visual check of every slide. Use when the user says "make a presentation from this repo",
  "generate slides from a GitHub repository", "build a deck about this project", "onboarding
  slides for this codebase", "a release talk for v2", "a lightning talk about this library", or
  "turn this repo into an editable PowerPoint".
license: MIT
compatibility: >-
  Needs git and Python 3.10+ with python-pptx 1.0.2 for PowerPoint output. Optional: Node 18+
  for Marp, Node 22.22+ and playwright-chromium for Slidev, GitHub CLI (gh) for star and issue
  counts, Pillow for contact sheets, fontTools for variable fonts, desktop PowerPoint on Windows
  or LibreOffice for rendering slides to images.
metadata:
  version: "2.0.0"
  last-verified: "2026-12-07"
---

# Repo to Presentation

Read the repository, write down what it proves, and build slides from that alone. Anything the
repository cannot prove (the audience's pain, impact, roadmap) is marked for a human, never
guessed. A PowerPoint deliverable is always native and editable.

## Inputs

1. **Repo**: a git URL or a local folder.
2. **Audience and length**: picks the template - `overview` (default), `deep-dive`, `release`,
   `lightning`, `onboarding`. Ask if unclear.
3. **Format**: `pptx` (default when the user says PowerPoint, deck or "something we can edit"),
   `marp`, `slidev`, `reveal`. Several are fine; they share one outline.
4. **Theme** (optional): a JSON file with `colors` (`background`, `text`, `primary`, `accent`)
   and `fonts` (`latin`, `arabic`, `mono`), like `${CLAUDE_SKILL_DIR}/examples/fieldnote.theme.json`.
   A brand file with the same keys works as is.
5. **Languages** (optional): Arabic and other right-to-left slides are supported.

## Phase 1 - Get the repo

```bash
git clone --filter=blob:none <URL> work/<name>     # full history for git facts, lighter download
```

For a private repo, use the user's own credentials (`gh auth status`); never ask them to paste a
token into the chat. Do not run the project's install scripts: reading is enough.

## Phase 2 - Facts and a first outline

```bash
python ${CLAUDE_SKILL_DIR}/scripts/repo_outline.py work/<name> --template overview \
  --audience "Engineering all-hands" --out outline.json
python ${CLAUDE_SKILL_DIR}/scripts/repo_outline.py work/<name> --facts-only   # just the facts
```

It reads the README (title, intro, sections, feature list, API headings, install and usage code),
manifests (`package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, `Makefile` targets), licence, file
tree (languages, tests, CI, Docker) and git history (commits, contributors, tags, recent subjects),
and writes slides of type `cover`, `bullets`, `stats`, `table`, `code`, `diagram` and `closing`.
Slides it cannot fill honestly carry a `todo`. It prints how many need human input.

Live GitHub numbers, when the user wants them, come from the API with a date on the slide:

```bash
gh api repos/<owner>/<repo> --jq '{stars: .stargazers_count, forks: .forks_count, issues: .open_issues_count}'
```

**Parallel analysis for larger repos.** Send these Agent calls in one message so they run at the
same time (use the Explore agent type where available, otherwise general-purpose). Each returns
facts with file paths, not prose:

- *Architecture*: "List the top-level components of `work/<name>`, what each does in one line,
  and how a request or data item flows between them. Give file paths as evidence. Do not guess
  a component you cannot see in code."
- *Narrative*: "From the README, docs, CHANGELOG and the 20 most recent issues or commits of
  `work/<name>`, state the problem the project solves and who it is for, quoting the source for
  each point. Say 'not stated' when the repo does not say it."
- *Code highlights*: "Pick 2-3 snippets of 5-15 lines from `work/<name>` that show the core idea
  (entry point, main abstraction, typical call). Give `file:line` ranges and why each matters.
  Skip config files that hold secrets or hostnames."

## Phase 3 - Edit the outline

Open `outline.json` and work through every `todo`: fill it from the agents' findings, ask the
user, or delete the slide. Keep author wording from the README where it exists. Respect the
design rules (one idea per slide, at most 6 bullets, titles that state the point, code of 5-15
lines). Show the user the slide titles with one line each and adjust before rendering when they
are available to review.

Never add a number, customer, benchmark, testimonial or "production-ready" claim that is not in
a source you read this session. Commit counts are not users.

Read `${CLAUDE_SKILL_DIR}/references/outline-patterns.md` when you need the outline fields per
slide type, a longer talk structure, or the table of where each fact may come from.

## Phase 4 - Render

**PowerPoint (editable, native):**

```bash
pip install python-pptx==1.0.2
python ${CLAUDE_SKILL_DIR}/scripts/outline_to_pptx.py outline.json -o deck.pptx \
  --theme theme.json [--logo logo.png] --strict
python ${CLAUDE_SKILL_DIR}/scripts/check_pptx_editable.py deck.pptx
```

`outline_to_pptx.py` places native text boxes, tables, rounded rectangles and glued arrow
connectors on a 1280x720 grid, sizes text to fit, sets right-to-left paragraphs for Arabic, and
puts sources and TODOs in the speaker notes. `--strict` exits 2 while TODOs or overflow warnings
remain. `check_pptx_editable.py` exits 2 if any slide is a full-slide picture.

Never deliver `marp --pptx` or `slidev export --format pptx` output as the PowerPoint: both are
one image per slide. If the deck must start in Slidev, `--format pptx-editable` is acceptable
after `check_pptx_editable.py` passes.

**Marp, Slidev, reveal.js:** write the Markdown or HTML from the outline, following
`${CLAUDE_SKILL_DIR}/examples/fieldnote.marp.md` for Marp, then build:

```bash
npx @marp-team/marp-cli@latest slides.md --pdf          # or -o slides.html
npx slidev export                                       # PDF; needs playwright-chromium
# reveal.js 6: open index.html; PDF via index.html?print-pdf in Chrome
```

Read `${CLAUDE_SKILL_DIR}/references/format-guide.md` when writing any of these formats: verified
versions, front matter, directives, reveal.js 6 paths and PDF export.

## Phase 5 - Fonts (only when the theme uses a brand font)

A PPTX references fonts; it does not carry them unless PowerPoint embeds them.

1. Prefer fonts present on the audience's machines (the default theme uses Arial and Consolas).
2. For a brand font: cut static weights from a variable font, install them, then let PowerPoint
   embed them (Windows):
   ```bash
   python ${CLAUDE_SKILL_DIR}/scripts/instance_font.py "Inter[opsz,wght].ttf" --family Inter --weight 400 --weight 700 --out-dir fonts/
   powershell -File ${CLAUDE_SKILL_DIR}/scripts/embed_fonts_powerpoint.ps1 -In deck.pptx -DryRun
   powershell -File ${CLAUDE_SKILL_DIR}/scripts/embed_fonts_powerpoint.ps1 -In deck.pptx -Out deck.embedded.pptx
   ```
3. Without PowerPoint, tell the user which fonts must be installed; `check_pptx_editable.py`
   lists them under "fonts at risk".

Read `${CLAUDE_SKILL_DIR}/references/editable-pptx.md` when building or debugging PowerPoint
output: the archetype method, geometry, every trap (shadows, transparency, Arabic, wrapping,
variable fonts, why hand-built font embedding fails) and the render loop.

## Phase 6 - Look at every slide

Render to images and inspect them; layout faults do not show in the XML.

- Windows with PowerPoint: the PowerShell `Export(..., "PNG", 1280, 720)` snippet in
  `references/editable-pptx.md`.
- Anywhere with LibreOffice: `soffice --headless --convert-to pdf deck.pptx`.
- Marp, Slidev, reveal.js: their PDF or PNG export.

```bash
python ${CLAUDE_SKILL_DIR}/scripts/contact_sheet.py render/ -o sheet.png --cols 3 --label
```

Then review. If the `deck-reviewer` subagent is installed, use it; otherwise spawn a
general-purpose Agent with the prompt in `${CLAUDE_SKILL_DIR}/agents/deck-reviewer.md`, giving it
the repo folder, the outline, the deck and the render folder. Fix every blocker and major finding,
re-render, and look again.

## Phase 7 - Deliver

Hand over local files: the deck(s), `outline.json` (so the deck can be regenerated), and a short
note listing sources used, TODOs left open, and fonts the recipient needs. Publishing anywhere
(a slide host, GitHub Pages, a static site host, a shared drive) or committing to the user's repo
happens only after the user explicitly confirms the destination.

## Gotchas this skill already handles

- Marp `--pptx` and Slidev `--format pptx` produce image slides; the checker catches them.
- Default python-pptx shapes carry a theme shadow; every shape here sets `shadow.inherit = False`.
- `fill.transparency` does nothing in python-pptx; solid tints are used instead.
- Arabic: `rtl="1"`, right alignment, a complex-script font (`a:cs`), mirrored accents, and no
  letter-spacing (it breaks joining).
- No autolayout in generated PPTX: text is measured and shrunk to fit, with warnings.
- Google Fonts serves one variable file for all weights; `instance_font.py` makes real statics.
- Writing font bytes into the PPTX yourself is marked "embedded" yet renders a fallback; let
  PowerPoint embed.
- A diagram is only drawn from components the repo shows; otherwise the slide is dropped.

## Scripts

| Script | Does | Needs |
|---|---|---|
| `scripts/repo_outline.py` | Repo scan to facts and outline JSON | stdlib, git |
| `scripts/outline_to_pptx.py` | Outline JSON to native, editable PPTX | python-pptx |
| `scripts/check_pptx_editable.py` | Fails screenshot decks; lists fonts at risk | stdlib |
| `scripts/contact_sheet.py` | Slide images to one sheet | Pillow |
| `scripts/instance_font.py` | Variable font to correctly named static TTFs | fontTools |
| `scripts/embed_fonts_powerpoint.ps1` | Embed installed fonts via PowerPoint | Windows, PowerPoint |

All Python scripts take `--help`, write nothing outside the paths you give them, and exit
non-zero with a plain message on bad input.
