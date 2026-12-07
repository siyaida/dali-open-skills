# Format guide (versions verified 2026-12-07)

| Tool | Version checked | Check it yourself |
|---|---|---|
| Marp CLI `@marp-team/marp-cli` | 4.5.1 | `npm view @marp-team/marp-cli version` |
| Slidev `@slidev/cli` | 53.2.1 (needs Node 22.22+) | `npm view @slidev/cli version engines` |
| reveal.js | 6.0.2 | `npm view reveal.js version` |
| python-pptx | 1.0.2 | `pip index versions python-pptx` |

## Marp (Markdown, simplest)

Needs Node 18+ and Chrome, Edge or Firefox for PDF, PPTX and images.

```markdown
---
marp: true
theme: default          # default | gaia | uncover
paginate: true
size: 16:9
header: "Fieldnote engine"
style: |
  section { font-family: Arial, sans-serif; color: #0F2A44; }
  h1, h2 { color: #0F2A44; }
  section::after { color: #3DD6B5; }
---

<!-- _class: lead -->
# Fieldnote engine
Answer every tender like your best one.

---

## Why this exists
- Bid teams answer the same questions in every tender
- Fieldnote drafts each answer from the best past ones

<!-- Speaker notes: an HTML comment that is not a directive becomes a presenter note. -->
```

```bash
npx @marp-team/marp-cli@latest slides.md -o slides.html      # HTML
npx @marp-team/marp-cli@latest slides.md --pdf               # PDF
npx @marp-team/marp-cli@latest slides.md --pptx --pptx-editable   # experimental, needs LibreOffice
npx @marp-team/marp-cli@latest -s .                          # preview server
```

Per-slide directives: `<!-- _class: lead -->`, `<!-- _backgroundColor: #0F2A44 -->`,
`<!-- _color: white -->`. Images: `![bg right:40%](diagram.png)`, `![w:300](logo.png)`.
Marp core does not render Mermaid by itself; pre-render diagrams to SVG (`npx
@mermaid-js/mermaid-cli -i a.mmd -o a.svg`) or use a Marp plugin.

`marp --pptx` without `--pptx-editable` produces slide images: not acceptable as a deliverable
PPTX (see `editable-pptx.md`).

## Slidev (Vue-based, best for developer talks)

```bash
npm init slidev@latest            # scaffold; Node 22.22+
npx slidev                        # dev server with presenter mode
npm i -D playwright-chromium      # required for exports
npx slidev export                 # PDF
npx slidev export --format pptx-editable   # native shapes; SVG/Mermaid stay pictures per element
npx slidev build                  # static SPA for hosting
```

```markdown
---
theme: seriph
title: Fieldnote engine
transition: slide-left
mdc: true
---

# Fieldnote engine

---
layout: two-cols
---

# How a tender flows
::left::
Upload, parse, retrieve, draft, review.
::right::
<<< @/services/drafting/draft.py#prompt {2-6}
```

Useful: `<v-clicks>` for progressive reveal, `layout: fact` for one big number,
`<<< @/path#region` to import code straight from the repo so slides stay in sync.
`--format pptx` (without `-editable`) exports images: not acceptable as a deliverable PPTX.

## reveal.js 6 (HTML, best for hosting on the web)

```html
<!doctype html>
<html lang="en">
<head>
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/reveal.js@6/dist/reveal.css">
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/reveal.js@6/dist/theme/white.css">
</head>
<body>
  <div class="reveal"><div class="slides">
    <section><h1>Fieldnote engine</h1><p>Answer every tender like your best one.</p></section>
    <section>
      <h2>Why this exists</h2>
      <ul><li class="fragment">Same questions in every tender</li>
          <li class="fragment">Drafts from the best past answers</li></ul>
      <aside class="notes">Pause here; ask who answered an RFP this month.</aside>
    </section>
  </div></div>
  <script src="https://cdn.jsdelivr.net/npm/reveal.js@6/dist/reveal.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/reveal.js@6/dist/plugin/notes.js"></script>
  <script>Reveal.initialize({ hash: true, slideNumber: true, plugins: [RevealNotes] });</script>
</body>
</html>
```

Version 6 moved paths: plugins are `dist/plugin/<name>.js` (was `plugin/<name>/<name>.js`), ES
modules are `.mjs`, and with npm imports the CSS is `reveal.js/reveal.css` (no `dist/`). Types ship
in the package; an official React wrapper exists as `@revealjs/react`.

PDF: open `index.html?print-pdf` in Chrome or Chromium, print, landscape, margins none,
background graphics on. `showNotes: 'separate-page'` puts notes on their own pages. For a CLI,
use decktape.

## python-pptx (PowerPoint)

Use `scripts/outline_to_pptx.py` rather than writing python-pptx by hand; it handles the traps in
`editable-pptx.md`. To start from a corporate template, load it
(`Presentation("template.pptx")`), list `prs.slide_layouts`, and adapt the archetype functions to
place text in that template's placeholders instead of free text boxes.
