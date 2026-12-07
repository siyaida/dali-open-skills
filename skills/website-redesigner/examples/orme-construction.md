# Worked example: Orme Construction

A full run of the workflow on the bundled fixture `examples/orme-old-site/`, a dated static
site for the fictional general contractor Orme Construction (graphite `#23262B`, safety orange
`#E8732A`, concrete `#D9D6D0`; « Bâtir juste. » / "Built right."). Every number below came
from running the scripts on 2026-12-07 with Node 24.13, Playwright 1.65.2 (Chromium),
Lighthouse 13.7.0, axe-core 4.14.1 and Astro 7.4.14, all on one Windows laptop.

## The request

> "Redesign our company site, orme-construction.example. It looks like 2009. Keep the pages
> people find us by, and show me what improved."

## Step 0: gate

Claude asked who owns the site (the user does), the scope (all public pages, English for now,
French and Arabic later), whether URLs may change (yes, with redirects), the brand source
(a one-page brand brief with three colours and the tagline), and image rights (none confirmed
yet). `redesign/brief.md` recorded the answers.

## Step 1: crawl

```bash
npx http-server examples/orme-old-site -p 8080 -c-1        # stands in for the live site
node "${CLAUDE_SKILL_DIR}/scripts/crawl.mjs" --url http://localhost:8080/ --dry-run
node "${CLAUDE_SKILL_DIR}/scripts/crawl.mjs" --url http://localhost:8080/
```

Dry run: 6 known URLs (start page and sitemap), 6 allowed, about 9 s at 1.5 s per request.
The real crawl:

| Found | Detail |
|---|---|
| 6 pages | `/`, `/services.html`, `/realisations.html`, `/about-us.html`, `/contact.html`, `/news/2019-new-depot.html` (linked only from the sitemap) |
| 1 skipped | `/admin/login.html`, disallowed by robots.txt |
| Metadata | no `lang` on any page; `about-us.html` with an empty description; one H1 per page |
| Structured data | `LocalBusiness` JSON-LD on the home page |
| Forms | `contact.html` posts to `/contact.php` |
| Assets | 4 images, all `rights=UNKNOWN`; 4 `<img>` tags without alt text |
| Brand hints | colours `#E5E5E5`, `#FFFFFF`, `#444444`, `#CCCCCC`; font Times New Roman; no logo, no favicon |

The brand hints describe the old site, not the brand: greys and a fallback serif. Tokens came
from the brand brief instead.

## Step 2: the "before"

```bash
node "${CLAUDE_SKILL_DIR}/scripts/screenshots.mjs" --inventory redesign/source/inventory.json --max 3 --out redesign/evidence/before/shots
node "${CLAUDE_SKILL_DIR}/scripts/lighthouse.mjs" --inventory redesign/source/inventory.json --max 3 --runs 3 --out redesign/evidence/before/lighthouse
node "${CLAUDE_SKILL_DIR}/scripts/a11y.mjs" --inventory redesign/source/inventory.json --max 3 --out redesign/evidence/before/a11y
```

axe found, on every page: `color-contrast` (grey `#888888` text, 3.54:1) and `html-has-lang`;
on the home and projects pages also `image-alt` (critical). The script exited 1, as it should.

## Step 3: brand

```bash
node "${CLAUDE_SKILL_DIR}/scripts/contrast.mjs" --palette "graphite=#23262B,safety=#E8732A,safety-ink=#A84A12,concrete=#D9D6D0,paper=#F7F6F3,white=#FFFFFF"
```

| Pairing | Ratio | Decision |
|---|---|---|
| graphite on paper | 14.04 | body text |
| graphite on safety orange | 5.00 | buttons: dark text on orange |
| safety orange on graphite | 5.00 | eyebrow text and focus ring on dark sections |
| safety orange on white | 3.04 | fails for text; fills only |
| safety-ink `#A84A12` on paper | 5.32 | links and the focus ring on light sections |
| concrete on graphite | 10.47 | text on the dark footer |

`safety-ink` is not in the brief. It was derived from the orange so links could stay on-brand,
and listed in the hand-over for the owner to approve.

## Step 4: plan

`examples/orme-url-map.csv`:

| Old | New | Why |
|---|---|---|
| `/services.html` | `/services/` | same page, clean URL |
| `/realisations.html` | `/projects/` | renamed for the English site |
| `/about-us.html` | `/` | thin page, merged into the home page |
| `/contact.html` | `/contact/` | same page |
| `/news/2019-new-depot.html` | `/projects/` | one old news item, now a project card |

All four images went on the placeholder list with a description of the photo needed.

## Step 5: build

The Astro starter, with copy from `redesign/source/pages/*.md` placed in `src/data/site.js`,
tokens in `global.css`, `GeneralContractor` JSON-LD (a `LocalBusiness` subtype) and the five
redirects in `public/_redirects`. `npm run build`: 6 pages in about 0.4 s.

## Steps 6 to 8: accessibility, SEO, comparison

```bash
node "${CLAUDE_SKILL_DIR}/scripts/a11y.mjs" --inventory redesign/source/inventory.json --base http://localhost:4321 --map redesign/url-map.csv --out redesign/evidence/after/a11y
node "${CLAUDE_SKILL_DIR}/scripts/seo-diff.mjs" --before redesign/source/inventory.json --after site/dist --map redesign/url-map.csv
node "${CLAUDE_SKILL_DIR}/scripts/evidence.mjs" --before redesign/evidence/before --after redesign/evidence/after --out redesign/evidence --map redesign/url-map.csv
```

(The "after" screenshots and Lighthouse runs use the same `--base` and `--map`.)

**Accessibility**: 0 axe violations on all 4 pages checked at mobile and desktop widths, 0
items left to review, visible focus on every Tab stop, no overflow at 200% text. The first
build had 4 "needs review" items: the placeholder labels sat on a semi-transparent background
that axe could not measure. A solid background fixed them.

**SEO**: 1 URL kept, 5 moved with a 301, 0 missing. Home page note: "structured data
narrowed: LocalBusiness -> subtype". Every title and description change was listed for
review; the merged pages (`/about-us.html`, the news item) take the title of their new page.

**Lighthouse** (median of 3 runs; mobile and desktop gave the same scores):

| Page | Accessibility | Best practices | SEO | Performance | LCP (mobile) |
|---|---|---|---|---|---|
| `/` | 64 ▲ 100 | 92 ▲ 100 | 83 ▲ 100 | 100 = 100 | 0.90 s ▲ 0.75 s |
| `/services.html` to `/services/` | 71 ▲ 100 | 92 ▲ 100 | 100 = 100 | 100 = 100 | 0.75 s = 0.75 s |
| `/realisations.html` to `/projects/` | 60 ▲ 100 | 92 ▲ 100 | 92 ▲ 100 | 100 = 100 | 0.90 s ▲ 0.75 s |

Performance is 100 on both sides because both sites are tiny and served from `localhost`.
The report says so instead of claiming a speed gain; real performance needs a draft deploy
and the live old site measured from the same network.

## Step 9: deploy

`predeploy-check.mjs --dir site/dist`: 12 files, 0.1 MB, no failures, one warning (7 image
placeholders still in the pages). The example stops here. A real run would ask before the
draft deploy, show the command, and ask again before `--prod`.

## Hand-over list

- `redesign/evidence/report.md` and `report.html`, `seo-report.md`, both `a11y-report.md` files
- Final `_redirects` (5 rules)
- Placeholder swap list: hero (site manager on a concrete deck), three project photos
- To confirm: the `safety-ink` link colour, the merged About text, the three numbers in the
  proof strip, form detection to be enabled on the Netlify site before launch
- Next: French and Arabic versions (`/fr/`, `/ar/` with `dir="rtl"` and hreflang)
