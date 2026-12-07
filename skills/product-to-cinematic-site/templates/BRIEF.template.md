# {{BRAND}} — cinematic scroll site · brief for every agent

Read this whole file and `00-source/facts.md` before doing anything. Root: `{{ROOT}}`.
(A filled example: `examples/maison-nadi/00-source/BRIEF.md` in the skill.)

## What we are making and for whom

A single-page, scroll-driven site in **{{LANGUAGES}}** for **{{BRAND}}**: {{ONE_SENTENCE_WHAT_IT_IS}}.
It covers {{THE_PRODUCT_OR_RANGE}}.

The one viewer who matters is **{{THE_VIEWER}}**. When the page ends they should feel: "{{THE_FEELING}}".
The bar is an award-level scroll experience, not a brochure. It must also simply work: fast, readable, no
broken beat.

{{IF_EARLIER_ATTEMPTS: where they are, what was wrong with them, "do not reuse their look, copy or code"}}

## Honesty rules (not negotiable)

- Product and company facts come only from `00-source/facts.md`. The maker's claims are attributed to the maker.
- {{WHAT_DOES_NOT_EXIST_YET: e.g. "the brand's presence in this market is a proposal; never write as if a
  partnership, shop, stock, team or client exists; use the conditional"}}
- No invented numbers, clients, testimonials, awards, people, addresses, prices or dates.
- One calm disclosure line in the footer, in each language: {{DISCLOSURE: what this page is, whose names and
  photos these are, that atmospheric images and films are AI-generated}}. Do not scatter disclaimers through the beats.
- AI images and films are atmosphere only. **No AI-made product, pack, label or packaging; no faces; no
  readable text; no fake customers.** The only products shown are the real photos in `03-assets/products-source/`.
- Robots: {{noindex,nofollow for a pitch or preview | index for a launched site}}.

## Brand

Files in `01-brand/`: `mark-paths.json` (the mark's pieces as SVG paths), `tokens.json`, the lockup SVGs.

- **The mark:** {{WHAT_IT_IS, its pieces by id, its tight viewBox}}.
- **How the mark plays:** {{what each piece can do on the page: part, rotate, fall, tile, act as a window for
  film}}. Never redraw or re-proportion the paths.
- **The logo is the mark + the name + the baseline**, in {{LOGO_LANGUAGES}}:
  {{NAME / BASELINE per language}}. Typeset as outlines, never AI-drawn. Where the full logo must appear:
  the loader, the header, the closing beat and footer, the Open Graph image.
- **Colour** (`tokens.json`): {{PALETTE with hex and role}}. {{ACCENT_RULE: e.g. "the accent is a thread, not a fill"}}
- **Type:** {{DISPLAY}} for headlines, {{UI}} for labels and the wordmark, {{BODY per script}}. Self-hosted
  from npm (`@fontsource…`). No runtime CDN of any kind.

## The story: "{{TITLE}}"

{{THE_IDEA in three sentences: the hero object, the journey the scroll follows, how the light moves.}}

| # | id | Light | What happens on screen | What it says |
|---|---|---|---|---|
| 0 | `loader` | | | — |
| 1 | `hero` | | | |
| … | | | | |
| n | `close` | | | |

Rules for a good beat table: 8 to 10 beats; one hero object that travels through them; at least one
scroll-scrubbed film, one live generative beat (WebGL or canvas), one beat with the real products, one
interactive beat where the visitor changes something, one beat about the audience's own world; the light
changes at least twice; the mark does something in three or more beats.

Copy is short: a beat carries a headline, one or two sentences and its labels. {{WHO_READS_WHICH_LANGUAGE and
the register each needs}}. Product and variant names stay as on the pack in every language.

## Languages and routes

- `/` is {{ROOT_LANGUAGE}}; the others at `/<code>/`; the root language also at `/<its code>/`. Real HTML
  files with the full copy in the markup, `hreflang` links, a visible switch.
- A visitor whose browser language is one of the others is sent there from `/` only (Netlify `Language`
  condition, 302, `force = true`); the switch always wins and is remembered.
- Right-to-left is designed, not mirrored by accident: logical CSS properties, horizontal beats reversed.

## Folder contract

```
00-source/   BRIEF.md, facts.md, the source material
01-brand/    mark source, mark-paths.json, tokens.json, lockups, prompts/
02-copy/     copy.skeleton.json (fixed keys + placeholder text), copy.<lang>.json, copy-notes.md
03-assets/   products-source/ (real photos; read-only), stills/, video/, prompts/, manifest.json, spend.md
site/        the Vite project; `npm run build` → site/dist/ (the only folder ever deployed)
08-qa/       screenshots, contact sheets, qa-report.md
_work/       scratch; never deployed
```

Stay inside the root. Do not deploy, do not `git` anything, do not publish anything: the orchestrator
deploys, and only after the user confirms. Never print or write API keys.

## Assets to produce (`03-assets/manifest.json` lists each: id, files, size, alt per language, model, cost)

One world: {{LOOK: backgrounds, light, lenses, grain, what never appears}}.

Stills (`03-assets/stills/<id>.jpg` about 2400 px wide, plus `-1600.webp` and `-800.webp`):

| id | Ratio | What |
|---|---|---|
| | | |

Films (silent, 5–8 s, 16:9, 1080p; mp4 + webm + poster):

| id | Use | What |
|---|---|---|
| | scroll-scrubbed / loop / optional | |

**Use the newest image and video models, looked up today.** `python <skill>/scripts/gen_image.py --list` and
`python <skill>/scripts/gen_video.py --list` print the models newest first (free). Pick the
newest-generation flagship of the leading families, not an older tier because it is cheaper. Record the
model and why in the manifest. {{OTHER_PROVIDER: if the user prefers another image or video provider, name it here}}

**Spend caps: stills USD {{7}}, films USD {{25}}.** Pilot one asset first; stop at the cap and report. Open
every image you keep and sample five frames of every film.

## Site engineering

- **Stack:** Vite + vanilla JavaScript modules; GSAP with ScrollTrigger (and SplitText, free since 3.13);
  Lenis; Three.js where a beat needs 3D. All from npm, bundled.
- **One template, one HTML file per language**, copy from `02-copy/copy.<lang>.json`; build against
  `copy.skeleton.json` until the final copy exists.
- **Every pinned beat is robust** at 1440×900, 1920×1080, 1280×720, 390×844 and 820×1180; scrolling back
  reverses cleanly; resizing re-measures; nothing clips in any language.
- **Fallbacks:** reduced motion and no-WebGL get a designed static page; without JavaScript the content is
  readable in order; controls stay keyboard-reachable.
- **Weight:** hero interactive in under 3 s on a laptop; sequences and films lazy; a phone frame set.
- **Finish:** {{the small expensive details: grain, pointer, progress thread, reveals, page colour easing}}.
- **Meta:** title and description per language, Open Graph image from the lockup, favicon, robots rule.
- `site/README.md` explains how to run, build and where each beat lives.
