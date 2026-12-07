# Maison Nadi — "Scent lives in linen" (reference scroll site)

One scroll-driven page in Arabic (`/` and `/ar/`), English (`/en/`) and French (`/fr/`), for a fictional
fragrance house. Vite + vanilla JS modules, GSAP (ScrollTrigger, SplitText; free, from npm), Lenis, Three.js
(playground only) and two small hand-written WebGL shaders (the weave, the dressed mark). Everything is bundled
from npm; no runtime CDN.

This is the **reference implementation** the engine agent reads. It is not a library: the beats, the look and the
motion of a new site come from that site's own brief. Every image here is a **labelled placeholder** that
`scripts/sync-assets.mjs` draws at build time; drop real media into `../03-assets/` and rebuild.

`dist/` is the only folder that gets deployed. Nothing in this project deploys by itself.

## Commands

```
npm install            once (Node 20.19+ or 22.12+, for Vite 8)
npm run sync           ../03-assets + ../01-brand  →  public/assets/, src/data/*.gen.json
npm run render         template + ../02-copy       →  index.html, ar/, en/, fr/index.html, 404.html (generated)
npm run dev            sync + render, then the Vite dev server (http://localhost:5173/en/)
npm run build          sync + render + vite build + postbuild checks  →  dist/
npm run build:fast     the same without re-syncing the media
npm run preview        serve dist/ on http://localhost:4173
python scripts/make-og.py   re-render the Open Graph image with the real fonts (needs Playwright + Pillow)
```

`npm run build` is the one command the integration step needs: it picks up whatever copy and media exist.
`node scripts/sync-assets.mjs --force` rebuilds every derived file.

QA switches (query string, any page): `?motion=0` static page as with reduced motion · `?webgl=0` no-WebGL
fallbacks · `?loader=0` skip the loader · `?qa=1` let animations keep real time on a slow software renderer.
`window.__site.goto('fibre', 0.5)` jumps to a beat at a given progress through its pinned range.

## How the mark flows in

- `../01-brand/mark-paths.json` (as `trace_mark.py` writes it) must hold three pieces named `upper`, `lower` and
  `drop`. Rename the traced pieces; never redraw them.
- `sync-assets.mjs` measures the viewBox and the box of each piece into `src/data/mark.gen.json`; `src/lib/mark.js`,
  the template and the CSS (`--mark-ar`, `--mark-k` on `<html>`) read it. A new mark needs no code change unless
  its pieces play differently.
- Outlined lockups (`lockup-*-ivory.svg`) are copied to `public/assets/brand/`; their intrinsic sizes come from
  their viewBox, so nothing shifts when they load.

## How copy flows in

- `scripts/render.mjs` reads `../02-copy/copy.<lang>.json`; if a file is missing or does not parse it falls back
  to `copy.skeleton.json` **for that language only**. A final file is merged over the skeleton key by key, so a
  missing key never breaks a page (array-length mismatches are printed as warnings). Keys that are not in the
  skeleton are ignored: add new keys to the skeleton first.
- The one template is `src/template.mjs` (a function that returns the whole document). All copy is in the markup;
  the page reads in order without JavaScript.
- Arabic is always rendered `lang="ar" dir="rtl"`, even on placeholder text.
- Display typography is done in the template, not in the copy files: `tie()` binds a word of one or two letters
  to the next with a no-break space (no "le / lin", "في / الخليج" at a line end), and `emph()` widens the
  emphasis to whole words (an attached Arabic و/ب/ل goes inside it) and holds the emphasis, a tied short word
  before it and the punctuation after it in a `.nobr` span. SplitText runs with `reduceWhiteSpace: false` so it
  keeps those no-break spaces. Arabic emphasis is colour, never italic. The punctuation after a Latin italic
  emphasis is its own `.pu` span, kerned in by `-.055em`.
- On Arabic pages, Latin runs inside Arabic sentences (a French quote, a brand name in brackets, a collection
  name) are wrapped in `<bdi>` by `bidi()` in the template, so the bidi algorithm cannot reorder their punctuation.
- The logo strings (name + baseline, Latin and Arabic) come from `../01-brand/tokens.json`, not from the copy.
- Scent tints and cloths (art direction, one per published scent) live in `src/data/scents.js`; the ids match
  `wardrobe.scents[].id` in the copy.
- Generated files, never edited by hand: `index.html`, `ar/`, `en/`, `fr/`, `404.html`, `src/data/*.gen.json`,
  everything in `public/` (see `.gitignore`).

## How assets flow in

`scripts/sync-assets.mjs` (safe to re-run; real media replaces placeholders in place):

| Source | Output | Notes |
|---|---|---|
| `01-brand/mark-paths.json`, `tokens.json`, `favicon.svg`, `lockup-*-ivory.svg` | `public/assets/brand/`, `public/favicon.svg`, `src/data/mark.gen.json` | also writes `arcs-mask.svg` / `drop-mask.svg` (CSS masks made of the same paths) |
| `03-assets/stills/<id>.jpg` (+ `-tall` variants) | `public/assets/stills/<key>-<width>.webp` | responsive WebP sets; never upscaled |
| `03-assets/video/<id>.mp4/.webm` or sized `<id>-1920.*`, `<id>-1280.*`, `<id>-poster.jpg` | `public/assets/video/` | largest + smallest size kept; phones get the small one. A film has no `src` and no `poster` in the markup: `src/lib/media.js` `arm()` adds them when its beat is near |
| `03-assets/video/drop-fall/f_001.webp…` and `drop-fall-sm/` | `public/assets/frames/drop-fall/l/` and `/s/` | copied untouched when already 1280×720 / 640×360 WebP; if only the film exists, 120 frames are cut from it (needs ffmpeg) |
| `03-assets/products-source/<key>*.jpg` (the maker's own packshots) | `public/assets/products/<key>-900.webp`, `-450.webp` | white studio backgrounds are lifted to pure white and shown with `mix-blend-mode: multiply` on a light arch; PNGs with a real cut-out stay transparent. Keys: `wash`, `mist`, `dose`, `sachet`, `gift` (`PRODUCTS` in the script) |
| — | `public/assets/grain.png`, `public/assets/og.jpg` | Open Graph image: `01-brand/og-image.*` if delivered, else the one `scripts/make-og.py` composed, else the outlined bilingual lockup on night |

Anything missing gets a **labelled placeholder**: stills in the palette, films as a slow drift over the first-frame
still (needs ffmpeg; without it the poster stays), a drawn frame sequence, and a white card for each product photo
("the maker's own photo goes here"). Product photos are never generated. The manifest lists every placeholder and
`postbuild` prints the list at the end of every build.

## Where each beat lives

| # | Beat | Module | What it does |
|---|---|---|---|
| 0 | loader | `src/beats/loader.js` | the arcs arrive and lock, the drop appears, bilingual logo; the mark then flies into the hero. Once per session, never with reduced motion, CSS fail-safe after 6 s |
| 1 | drop | `src/beats/drop.js` | 2D canvas: the hero film clipped by the two arc paths (`Path2D` on the mark data), so it is only visible through the mark; the soft inner shadow is baked once per size into an offscreen canvas; pinned: the arcs part, the drop falls on a thread; the parted arcs fade only in the last 14% so no empty frame opens before the next beat |
| 2 | fall | `src/beats/fall.js` | pinned canvas image sequence scrubbed by scroll; progressive lazy preload; phone set ≤ 720 px; poster underneath |
| 3 | fibre | `src/beats/fibre.js` | fragment shader: loose yarn tightens into a plain weave with rose threads and settling lights; the maker's claims appear one by one, attributed; dawn turns the page light |
| 4 | range | `src/beats/range.js` | pinned horizontal travel (right-to-left in Arabic), real packshots on light arches |
| 5 | wardrobe | `src/beats/wardrobe.js` | one swatch per scent; a shader re-dresses the mark (mask from the mark paths over a tinted cloth texture); hover, tap, focus and arrow keys |
| 6 | gulf | `src/beats/gulf.js` | pinned full-bleed chapters with a curved cloth-wipe (CSS mask) and a sheen; the opening chapter can be a film |
| 7 | house | `src/beats/house.js` | the proposal. If the optional `silk-reveal` film is rejected or missing, the arch holds the still `mark-covered` with a slow push-in, and a thread draws the mark beside it |
| 8 | play | `src/beats/play.js` | Three.js (lazy chunk): the mark extruded from the SVG paths, drag with inertia, four materials, pattern mode, the drop falls and rings. The chips stay in the tab order before the 3D arrives; if the 3D fails, the flat mark stays |
| 9 | close | `src/beats/close.js` | the arcs close on the drop; Netlify form sent with fetch; footer with the disclosure line |

Shared: `src/lib/scroll.js` (Lenis + ScrollTrigger on one ticker), `theme.js` (page colour night → light → dusk →
night), `thread.js` (the scroll thread + beat index + travelling drop), `cursor.js` (pointer drop), `reveal.js`
(line masks; `[data-reveal]` parts fade with opacity only, never visibility, so controls stay in the tab order),
`glquad.js` (minimal WebGL quad), `mark.js` (geometry, mask canvas), `media.js` (lazy films), `lockup.js`
(baseline fitted to the name's width), `env.js` (capabilities). Styles: `src/styles/base.css` (tokens, type,
chrome, loader) and `beats.css` (one block per beat). The fixed header has a veil of the page colour under it so
copy scrolling past never runs into the lockup; `main.js` lifts it over full-bleed beats.

## Meta

Per language: `<title>`, description, Open Graph and Twitter title/description from `copy.<lang>.json` `meta`,
`og:locale` (+ alternates), `og:image` 1200×630 with alt, `hreflang` for ar/en/fr and `x-default` → `/`, `robots
noindex,nofollow` (plus the `X-Robots-Tag` header in `netlify.toml`): this example is in **pitch mode**. For a
launch, remove the robots meta and header and add a canonical link. URLs are root-relative unless the deploy URL
is known at build time: set `SITE_URL=https://…` (or let Netlify's own `URL` apply during a Netlify build) and
`hreflang`, `og:url` and `og:image` become absolute, which is what link previews need.

## Fallbacks

The stylesheet's default is the **static page**; everything cinematic is scoped under `html.motion`.

- No JavaScript: every beat, image and line of copy in order; the mark is a CSS mask over the hero still; the
  form posts natively to Netlify.
- `prefers-reduced-motion`: the same static page, no pins, no films, no loader; choosing a scent, the 3D mark
  (user-driven) and the form still work.
- No WebGL: the weave becomes the `weave-macro` still, the wardrobe mark a CSS-masked tinted texture, the
  playground the flat mark.
- Canvases and films pause when off screen (`watch()` / `loop()` in `env.js`).

## Netlify

`netlify.toml` (base directory `site/`): publish `dist`, security headers and a CSP with no third-party host,
immutable cache for `/_v/*` (hashed JS, CSS, fonts), one-day cache for `/assets/*` (media is not hashed), and the
`Language` redirects on `/` only (French → `/fr/`, English → `/en/`, `force = true` because `/index.html` exists).
The switch links to `/ar/`, `/en/`, `/fr/` and stores the choice in `localStorage`; an inline script in `<head>`
sends a returning visitor to the stored language when they arrive from outside the site. The form is named
`contact` (`FORM` in the template; fields: name, email, message, language; honeypot `bot-field`) and posts to the
page's own path, never to `/`. New Netlify sites have form detection off: see the skill's deploy reference.

## Weight

Measured on the original production run (December 2026, real media, headless Chromium on localhost): `dist/`
about 14 MB in all, of which hashed JS/CSS/fonts about 1.3 MB; first view about 0.7 to 1.1 MB per page and size;
cumulative layout shift 0 (every image and film has width and height, fonts swap under the loader). This
placeholder build is lighter (about 3.8 MB). Three.js is a lazy chunk (about 200 kB gzip with SVGLoader) fetched only when the
playground nears the viewport.

## Known weak points

- Verified in headless Chromium with a software WebGL renderer. Real Safari on macOS/iOS and real GPUs must be
  checked by a person; motion is never judged at real frame rate by an agent.
- Playwright's WebKit build on Windows is not Safari: on the original run it drew a variable display font at
  the wrong weight and never loaded the films. Treat it as a hint to test real Safari, not as a verdict.
- Firefox prints WebGL performance warnings when the playground builds its PMREM environment. Warnings, not errors.
- The hero draws a video through two clip paths every frame; the weave is a full-screen fragment shader
  (resolution capped, lower on phones). Both are the heaviest things on weak GPUs.
- On phones the horizontal `range` beat does not snap: a panel can rest half way.
- The playground's drop hit-test is a screen-space radius, not a mesh raycast.
- Media under `/assets/` is not content-hashed: after replacing a film or still, the one-day cache applies.
