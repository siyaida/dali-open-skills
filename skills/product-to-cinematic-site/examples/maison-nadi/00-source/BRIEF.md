# Maison Nadi — linen scents for the Gulf · brief for every agent

Read this whole file and `00-source/facts.md` before doing anything. Root: the folder that holds this file's
parent (`maison-nadi/`).

> Example brief. Maison Nadi is a fictional French fragrance house invented for this skill. It shows the
> level of detail a brief needs; every name, product and claim in it is made up.

## What we are making and for whom

A single-page, scroll-driven site in **Arabic, English and French** for **Maison Nadi in the Gulf**, a
proposed Gulf house for the French fragrance house **Maison Nadi**. It covers one part of the range: the
**Linge collection** of scented home textiles (eau de linge, fabric mist, single doses, wardrobe sachets, a
gift set).

The one viewer who matters is **the founder of Maison Nadi**, who reads French first. When the page ends
they should feel: "these people understand my product better than my own site does, and they have already
imagined its Gulf home." The bar is an award-level scroll experience, not a brochure. It must also simply
work: fast, readable, no broken beat.

## Honesty rules (not negotiable)

- Product and company facts come only from `00-source/facts.md`. The maker's claims are attributed to the maker.
- Maison Nadi in the Gulf is a proposal. Never write as if a partnership, shop, stock, team, city or client
  exists. Write the vision in the conditional or as an invitation.
- No invented numbers, clients, testimonials, awards, people, addresses, prices or dates.
- One calm line in the footer, in each language: *concept preview; Maison Nadi is fictional; every image is
  a labelled placeholder.* (On a real run: whose names and photos these are, and that atmospheric images
  and films are AI-generated.) Do not scatter disclaimers through the beats.
- AI images and films are atmosphere only: cloth, light, dew, architecture. **No AI-made product, bottle,
  label or packaging; no faces; no readable text; no fake customers.** The only products shown are the
  maker's photos in `03-assets/products-source/` (empty in this example: the site draws labelled cards).
- `noindex,nofollow` on every page (pitch mode).

## Brand

Files in `01-brand/`: `mark-paths.json` (three pieces: `upper` dome, `drop` dew drop, `lower` bowl),
`mark-ink.svg`, `mark-ivory.svg`, `favicon.svg`, `tokens.json`, the lockups.

- **The mark:** a dome over a bowl, like an arch over a basin; between them hangs a dew drop, drawn as its
  own rose-dust piece. Tight viewBox `70 40 859 920`.
- **How the mark plays:** the dome and the bowl part like curtains and close again; the drop falls, rings
  and fills; the two arcs are a window for film; the pieces tile into a textile repeat. Never redraw or
  re-proportion the paths.
- **The logo is the mark + the name + the baseline**, available together in Latin and Arabic:
  - English: `MAISON NADI` over `SCENT, AT HOME`
  - French: `MAISON NADI` over `LE PARFUM À LA MAISON`
  - Arabic: `ميزون ندي` over `العطر يسكن البيت`
  Outlined lockups in `01-brand/` (`lockup-<lang>-*.svg`, `lockup-bilingual-*.svg`). Where the full logo
  appears: loader, header, `play`, `close` and footer, the Open Graph image.
- **Colour** (`tokens.json`): night `#140E0B`, oud `#4A3426`, rose dust `#C9918A`, rose soft `#E6BDB5`,
  dune `#E9DCC7`, ivory `#F4ECDF`, muted `#A9968C`. Rose is a thread, not a fill: thin lines, the drop, one
  word of emphasis.
- **Type:** Latin display Fraunces (variable, light, italic for the one emphasised word); UI, labels,
  wordmark and Arabic headlines Readex Pro; Arabic body IBM Plex Sans Arabic. Self-hosted from npm.

## The story: "Scent lives in linen"

The dew drop between the arcs is the hero. The scroll follows it: it leaves the mark, falls, enters the
cloth, stays in the fibre and ends up on the textiles of Gulf life. Light moves **night → day → dusk →
night**. A thin rose thread runs down the page, drawn by the scroll.

| # | id | Light | What happens on screen | What it says |
|---|---|---|---|---|
| 0 | `loader` | night | The arcs arrive and lock; the drop appears between them. Under 2 s, once per session. | — |
| 1 | `drop` | night | Hero. The mark fills the viewport; film `silk-flow` is visible only through the two arcs. As the scroll starts the arcs part and the drop falls. | Scent lives in linen. |
| 2 | `fall` | night | Pinned, scroll-scrubbed frame sequence `drop-fall`: the drop lands on linen; a ring spreads through the weave. Three lines in turn. | It starts as a single drop of dew. |
| 3 | `fibre` | night → dawn | Pinned live WebGL weave: pale and rose threads tighten into cloth. The maker's five claims, attributed. | Held in the fibre, not on it. |
| 4 | `range` | day | Pinned horizontal travel: three gestures with the real packshots on light arches (Eau de linge, Brume de tissu, Dose), then two companions. | Three gestures. One house. |
| 5 | `wardrobe` | day | Twelve scents as cloth swatches; choosing one re-dresses the large mark in that cloth. Keyboard reachable. | Dress the house in a scent. |
| 6 | `gulf` | dusk | Full-bleed chapters with a curved cloth-wipe: thobe, abaya, majlis, guest bed. Film `linen-breeze` behind one. | Here, every cloth already wears a scent. |
| 7 | `house` | night | The proposal: four pillars, conditional voice. Film `silk-reveal` if accepted, else the still `mark-covered`. | A house of its own, in the Gulf. |
| 8 | `play` | night | The mark as a live 3D object (Three.js, extruded from the paths): drag, four materials, pattern mode, the drop falls and rings. | A mark you can hold. |
| 9 | `close` | night | The arcs close on the drop. Form (name, email, message; form name `contact`), footer with the concept line. | Let the scent come home. |

Copy is short. The founder reads French first: the French must be as good as French luxury copy; the
Arabic must read as written by a Gulf copywriter (modern standard, warm, Western digits); English is the
neutral master. Scent and product names stay in French in all three languages.

## Languages and routes

- `/` Arabic (`lang="ar" dir="rtl"`), also at `/ar/`; `/en/` English; `/fr/` French. Real HTML files with
  the full copy in the markup, `hreflang` links, a visible switch (العربية · EN · FR).
- From `/` only: browser language French → `/fr/`, English → `/en/` (Netlify `Language`, 302,
  `force = true`). The switch always wins and is remembered.
- Right-to-left is designed: logical CSS properties; the `range` beat travels right-to-left in Arabic.

## Folder contract

```
00-source/   BRIEF.md, facts.md
01-brand/    mark source, mark-paths.json, tokens.json, lockups, prompts/
02-copy/     copy.skeleton.json, copy.en.json, copy.fr.json, copy.ar.json, copy-notes.md
03-assets/   products-source/ (the maker's photos; read-only), stills/, video/, prompts/, manifest.json, spend.md
site/        the Vite project; `npm run build` → site/dist/ (the only folder ever deployed)
08-qa/       screenshots, contact sheets, qa-report.md
_work/       scratch; never deployed
```

Stay inside the root. Do not deploy, do not `git` anything, do not publish anything. Never print or write
API keys.

## Assets to produce

One world. Night: near-black warm backgrounds (`#140E0B`), ivory and rose light, real fabric physics, macro
lenses, shallow depth of field, barely any grain. Day: dune-coloured linen in soft morning light through
sheer curtains. No text, no logo other than our mark, no products, no faces.

Stills (`03-assets/stills/<id>.jpg` about 2400 px wide, plus `-1600.webp` and `-800.webp`):

| id | Ratio | What |
|---|---|---|
| `silk-night` | 16:9 | Ivory silk flowing across a dark void, rose rim light. First frame of `silk-flow`. |
| `drop-start` | 16:9 | Macro: one dew drop hanging above taut ivory linen. First frame of `drop-fall`. |
| `weave-macro` | 16:9 | Extreme macro of pale and rose threads crossing; the no-WebGL weave. |
| `linen-day` | 16:9 | Dune linen in morning light, soft folds, wide empty area; background of `range`. |
| `thobe` | 16:9 and 4:5 | A pressed white thobe on a dark wood valet; no person. |
| `abaya` | 16:9 and 4:5 | Black crepe in motion catching warm light; cloth only. |
| `majlis` | 16:9 | A contemporary majlis: low seating, woven cushions, evening light. |
| `guest-bed` | 16:9 | Crisp white bed linen turned down, dusk light through sheer curtains. |
| `mark-embroidered` | 1:1 | Our mark embroidered in rose thread on ivory linen. Mark sent as reference. |
| `mark-jacquard` | 1:1 | Our mark woven tone-on-tone into dark jacquard, as a repeat. Reference. |
| `mark-satin` | 1:1 | Our mark as a sculpture half-covered by ivory satin. Last frame of `silk-reveal`. |
| `mark-covered` | 1:1 | The same sculpture fully draped. First frame of `silk-reveal`. Optional. |
| `cloth-linen`, `cloth-satin`, `cloth-velvet`, `cloth-cotton` | 1:1 | Flat, evenly lit, neutral light-grey fabric textures; the site tints them per scent. |

Films (silent, 8 s, 16:9, 1080p; mp4 + webm + poster):

| id | Use | What |
|---|---|---|
| `drop-fall` | scroll-scrubbed | From `drop-start`: the drop falls in slow motion, lands, a soft ring spreads through the weave. Camera locked. 120 frames at 1280×720 plus a 640×360 phone set. |
| `silk-flow` | hero loop, seen through the arcs | From `silk-night`: silk drifting slowly; clean loop. |
| `linen-breeze` | ambient loop | White linen moving in a warm breeze, low gold backlight. |
| `silk-reveal` | optional | First frame `mark-covered`, last frame `mark-satin`. Keep only if the mark is exact in every sampled frame. |

**Models:** look them up today with `gen_image.py --list` and `gen_video.py --list`; newest-generation
flagships; record the model and why in the manifest. **Caps: stills USD 7, films USD 25.** Pilot one asset
first; stop at the cap and report.

## Site engineering

- Vite + vanilla modules; GSAP ScrollTrigger and SplitText; Lenis; Three.js for the playground; a small
  fragment shader for the weave. All from npm.
- One template, four pages: `index.html` (ar), `ar/`, `en/`, `fr/`, plus `404.html`. Build against
  `copy.skeleton.json` until the final copy exists.
- Every pinned beat correct at 1440×900, 1920×1080, 1280×720, 390×844 and 820×1180; scrolling back reverses
  cleanly; resizing re-measures; nothing clips in any language.
- Reduced motion and no-WebGL get a designed static page; without JavaScript everything reads in order.
- Finish: faint grain; a small rose drop that follows the pointer on desktop; the thread drawn by scroll
  with a knot at each beat; a discreet beat index; line-masked headline reveals; the page colour easing
  between light states.
- Meta per language, Open Graph image from the bilingual lockup, favicon, `noindex`.
