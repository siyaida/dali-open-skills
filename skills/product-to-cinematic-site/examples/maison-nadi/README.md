# Example: Maison Nadi (fictional)

Maison Nadi (ميزون ندي) is a fictional French fragrance house launching scented home textiles in the Gulf.
Arabic at `/`, English at `/en/`, French at `/fr/`. Everything here was invented for this skill: the house,
its products, its claims, its scents. No real brand asset ships.

It shows the shape of every output of a run, kept small:

| Folder | What is in it |
|---|---|
| `00-source/` | A filled `BRIEF.md` (beat table, asset tables, caps) and `facts.md` with a "do not state" list |
| `01-brand/` | The mark (`mark-source.png` → `mark-paths.json`, three named pieces), `tokens.json`, 16 outlined lockups, favicon, logo prompts |
| `02-copy/` | The copy skeleton, the English master, the French and Arabic transcreations, copy notes |
| `03-assets/` | Empty on purpose: the build draws a labelled placeholder for every still, film and product photo |
| `site/` | The full source of the scroll site (10 beats, Vite + GSAP + Lenis + Three.js) |
| `08-qa/` | A desktop contact sheet of the placeholder build and a short QA report |

## Build the site (offline, no key)

```
cd site
npm install
npm run build        # → site/dist/ : index.html (ar), ar/, en/, fr/, 404.html
npm run preview      # http://localhost:4173/en/
```

Node `^20.19.0 || >=22.12.0` (Vite 8). The build lists every placeholder it drew. `ffmpeg` is optional:
without it the film placeholders stay as posters.

## Rebuild the brand files (offline)

The mark is drawn by a script instead of an image model, so the example ships no AI output:

```
python 01-brand/draw_mark.py 01-brand/mark-source.png
python ../../scripts/trace_mark.py 01-brand/mark-source.png 01-brand --names upper,drop,lower
curl -L --create-dirs -o _work/ReadexPro-VF.ttf "https://github.com/google/fonts/raw/main/ofl/readexpro/ReadexPro%5BHEXP%2Cwght%5D.ttf"
python ../../scripts/make_lockups.py 01-brand --font _work/ReadexPro-VF.ttf     # → 16 lockup SVGs
python ../../scripts/validate_copy.py 02-copy --brand 01-brand
```

Readex Pro is under the SIL Open Font License; it is downloaded, read and never copied into the outputs
(the lockups are outlines). The site's fonts come from `@fontsource` packages on npm.

## What a real run adds

Real product photos in `03-assets/products-source/`, AI stills and films with a manifest and spend log,
contact sheets for every language and viewport, and a QA report that walks every fallback.
