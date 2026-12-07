---
name: website-redesigner
description: >-
  Redesigns an existing website from its URL into a modern, accessible static build that keeps
  its search rankings. Crawls the site politely with a real browser (robots.txt, rate limits,
  owner permission first), inventories pages, metadata, structured data and assets with their
  rights status, derives brand tokens with contrast checks, plans the URL map, rebuilds on a
  tested Astro 7 and Tailwind 4 starter, checks WCAG 2.2 AA, verifies SEO preservation
  (redirects, titles, canonicals, JSON-LD), and produces before and after evidence: screenshots
  at three viewports plus Lighthouse and axe scores. Netlify deploy is optional and gated. Use
  when the user asks to "redesign a website", "rebuild our site", "modernise this site", "make
  a better version of this website", "scrape and redesign a site", "migrate a site to Astro
  without losing SEO", "show before and after Lighthouse scores", or "redesign and deploy to
  Netlify".
license: MIT
compatibility: >-
  Needs Node.js 22.19+ for Lighthouse 13 and 22.23.4+ (24 LTS recommended) for Astro 7, plus npm.
  Local Playwright with Chromium, axe-core and Lighthouse are installed per project. Optional:
  Firecrawl, Hyperbrowser or Playwright MCP servers, Claude in Chrome, netlify-cli 27. No API
  keys needed for the default path.
metadata:
  version: "2.0.0"
  last-verified: "2026-12-07"
---

# Website redesigner

Turn an existing site into a faster, clearer, accessible one without losing what already works:
its URLs, its search traffic, its facts, and the owner's rights over the content.

Every redesign ends with evidence, not adjectives: the same pages, captured and scored before
and after, on the same machine.

## The workflow

| Step | What you do | What you show |
|---|---|---|
| 0 | Permission and scope gate | `redesign/brief.md` |
| 1 | Crawl the current site | `inventory.json`, `assets.csv`, `brand.json`, page text |
| 2 | Capture the "before" | screenshots, Lighthouse, axe |
| 3 | Brand analysis | tokens with contrast ratios |
| 4 | Plan | page outline, `url-map.csv`, asset swap list |
| 5 | Build | the new site, building cleanly |
| 6 | Accessibility | axe at zero serious issues, manual checklist done |
| 7 | SEO preservation | `seo-report.md` with zero missing URLs |
| 8 | Capture the "after" and compare | `evidence/report.md` and `report.html` |
| 9 | Deploy (optional, gated) | a draft URL, then production only on a yes |

Keep everything the scripts write under `redesign/` in the working folder. That folder never
ships (the template's `.gitignore` and `predeploy-check.mjs` both enforce it).

## Step 0: permission and scope gate

Stop and ask before any crawl. Redesign a site only for its owner or with the owner's
permission. Confirm, in one message:

1. **Whose site is it**, and does the user own it or have permission to redesign it? If neither,
   offer a design study using the user's own content instead, and do not crawl.
2. **Scope**: which pages or sections, how many (default cap 25), which languages.
3. **Keep or change URLs?** Default: keep every URL that has traffic; redirect the rest.
4. **Brand source**: a brand guide, or derive from the live site (hints only)?
5. **Images**: which photos does the owner hold rights to? Everything else becomes a placeholder.
6. **Target**: static site on Netlify (default), or another host.

Write the answers to `redesign/brief.md`. A pitch to a site you do not own is still possible;
it uses placeholders for every image and is never published without the owner's consent.

## Setup (once per project)

```bash
mkdir my-redesign && cd my-redesign
npm init -y
npm i -D playwright axe-core lighthouse@13
npx playwright install chromium
```

The scripts resolve these packages from the current folder, so run them from here.

## Step 1: crawl the current site

Start with a dry run. It reads `robots.txt` and the sitemaps, prints what it would fetch and
how long it would take, and writes nothing:

```bash
node "${CLAUDE_SKILL_DIR}/scripts/crawl.mjs" --url https://www.site.example --dry-run
node "${CLAUDE_SKILL_DIR}/scripts/crawl.mjs" --url https://www.site.example --contact "you@site.example"
```

What it does: one page at a time, at least 1.5 s apart (a larger `Crawl-delay` wins), honours
`robots.txt` per RFC 9309 (and stops if it is unreachable), follows sitemaps, and identifies
itself in the User-Agent. It extracts titles, descriptions, canonicals, `lang`, Open Graph,
hreflang, headings, JSON-LD types, links, images (with alt text), forms, page text and brand hints.

- `--download-assets` only for a site whose images the owner has rights to.
- `--ignore-robots` only with the owner's written permission; it is recorded in the inventory.

Other crawlers work too (Firecrawl, Hyperbrowser, Playwright MCP, Claude in Chrome). None is
required. Read [references/scraping.md](references/scraping.md) when the site blocks headless
browsers, needs JavaScript the crawl misses, or you want to use an MCP scraper instead.

## Step 2: capture the "before"

Do this now, before anything changes. Use the same machine and settings for the "after".

```bash
node "${CLAUDE_SKILL_DIR}/scripts/screenshots.mjs" --inventory redesign/source/inventory.json --out redesign/evidence/before/shots
node "${CLAUDE_SKILL_DIR}/scripts/lighthouse.mjs" --inventory redesign/source/inventory.json --out redesign/evidence/before/lighthouse
node "${CLAUDE_SKILL_DIR}/scripts/a11y.mjs" --inventory redesign/source/inventory.json --out redesign/evidence/before/a11y
```

Screenshots: mobile 390, tablet 768 and desktop 1440 wide, full page, animations frozen,
lazy images loaded. Lighthouse: mobile and desktop, three runs each, median kept.
Read [references/evidence.md](references/evidence.md) when choosing pages, reading noisy
scores, or presenting the comparison.

## Step 3: brand analysis

`brand.json` holds hints: colours weighted by painted area, fonts, logo candidates, favicons,
`:root` variables. Treat them as a starting point. Prefer the owner's brand guide when there is
one; an old site is often off-brand.

Produce a short token set (ink, paper, one accent, one accent-for-text, two type families) and
check every text pairing for contrast **before** building: 4.5:1 for body text, 3:1 for large
text, icons and control borders. Bright brand accents usually fail as text on white; keep them
as fills behind dark text and derive a darker "ink" shade for links.

```bash
node "${CLAUDE_SKILL_DIR}/scripts/contrast.mjs" --palette "ink=#23262B,accent=#E8732A,accent-ink=#A84A12,paper=#F7F6F3"
```

Read [references/brand-analysis.md](references/brand-analysis.md) for the contrast method,
font substitution and the token format the template uses.

## Step 4: plan

1. **Outline** each page from `redesign/source/pages/*.md`. Keep the owner's facts and claims
   word for word unless the owner approves a rewrite; tighten wording, never invent numbers,
   clients or awards.
2. **URL map**: list every old URL (crawled pages and sitemap entries) in
   `redesign/url-map.csv` (`old,new`, header row). Same path where possible; a 301 to the
   closest page otherwise; a 410 only when the owner agrees.
3. **Assets**: fill the `rights` column of `assets.csv` (`owned`, `licensed`, `unknown`).
   Anything not `owned` or `licensed` becomes a `Placeholder` with a description of the photo
   needed, and goes on the swap list in the hand-over.

Read [references/redesign-patterns.md](references/redesign-patterns.md) when deciding page
structure, navigation, motion or multilingual and right-to-left layouts.

## Step 5: build

Default stack: the starter in `templates/astro-tailwind/` (Astro 7, Tailwind CSS 4,
`@astrojs/sitemap`, static output, a Netlify form, `_redirects`, security headers). It was
built and audited for this skill. Copy it, then replace the content in `src/data/site.js`:

```bash
cp -r "${CLAUDE_SKILL_DIR}/templates/astro-tailwind" site && cd site
npm install && npm run build && npm run preview
```

Alternatives: Next.js 16 with `output: 'export'` when the owner's team already works in React;
plain HTML for a one-page site. The template README lists what each file does.

## Step 6: accessibility (WCAG 2.2 AA)

```bash
node "${CLAUDE_SKILL_DIR}/scripts/a11y.mjs" --inventory redesign/source/inventory.json \
  --base http://localhost:4321 --map redesign/url-map.csv --out redesign/evidence/after/a11y
```

The script runs axe-core with the WCAG 2.0 to 2.2 A/AA tags at mobile and desktop widths,
tabs through the page looking for a visible focus indicator, and doubles the text size to
look for horizontal scroll. Target: zero critical or serious violations, and every "needs
review" item looked at. Automated checks find only part of the problems, so finish with the
manual list (keyboard path, screen reader pass, 320 px reflow, target size, focus not hidden
under a sticky header). Read [references/accessibility.md](references/accessibility.md) for
the checklist and the criteria new in 2.2.

## Step 7: SEO preservation

```bash
node "${CLAUDE_SKILL_DIR}/scripts/seo-diff.mjs" --before redesign/source/inventory.json \
  --after site/dist --map redesign/url-map.csv --out redesign/seo-report.md --redirects redesign/_redirects.suggested
```

It pairs every old URL with its new page and fails on any URL with no home, or a page marked
`noindex`. It flags missing titles, descriptions, canonicals, `lang` and H1s, lost JSON-LD types
(a more specific subtype counts as kept), and lists every changed title and description for
review. Copy the reviewed redirect lines into `public/_redirects`.
Read [references/seo-preservation.md](references/seo-preservation.md) for redirects, canonicals,
hreflang, sitemaps, structured data and the launch-day checks.

## Step 8: capture the "after" and compare

Run the Step 2 commands against the local preview with `--base http://localhost:4321 --map
redesign/url-map.csv` and `--out redesign/evidence/after/...`, then:

```bash
node "${CLAUDE_SKILL_DIR}/scripts/evidence.mjs" --before redesign/evidence/before \
  --after redesign/evidence/after --out redesign/evidence --map redesign/url-map.csv
```

`report.md` holds the Lighthouse table with deltas; `report.html` shows the screenshots side by
side. Say plainly where a score did not move or got worse.

## Step 9: deploy to Netlify (optional, gated)

Deploying is outward-facing. Ask before each of these steps, and show the exact command:

1. `node "${CLAUDE_SKILL_DIR}/scripts/predeploy-check.mjs" --dir site/dist`: it fails on `.env`
   files, keys, `.git`, `node_modules`, the `redesign/` folder and other things that must never
   be uploaded. Fix every FAIL.
2. **Draft deploy** (not public on the main URL):
   `npx -p netlify-cli@27 netlify deploy --dir site/dist --site <site-id> --no-build --json`.
   Always pass `--site` and `--dir`; read back the site name and the draft URL it printed.
3. **Production** only after the user has looked at the draft and said yes: add `--prod`.

Never deploy from a folder that is not the build output. Never put a token in a file; use
`NETLIFY_AUTH_TOKEN` from the environment or `netlify login`. Read
[references/netlify-deploy.md](references/netlify-deploy.md) for forms, redirects, headers,
functions and the deploy gotchas.

## Hand-over

Give the owner: the build (or the draft URL), `evidence/report.md` and `report.html`,
`seo-report.md` with the final `_redirects`, the accessibility report and what was checked by
hand, the placeholder swap list from `assets.csv`, and the open questions (claims to confirm,
facts that changed, content left out).

## Gotchas this skill already knows

- An old site is often off-brand: the crawl of the example found greys and Times New Roman;
  the real palette came from the brand brief.
- Bright accents (for example `#E8732A`, 3.0:1 on white) fail as text; use them as fills.
- A local static site scores 100 on Lighthouse performance before and after; the visible gains
  are in accessibility, best practices and SEO. Measure real performance on the live host.
- `robots.txt` that returns 5xx means "disallow everything" (RFC 9309), not "no rules".
- Old URLs listed only in the sitemap still need a home or a redirect; the crawl keeps them.
- Netlify does not apply a `_redirects` rule when a file exists at the old path, unless the
  rule is forced with `301!`.
- New Netlify sites have form detection off; a form deploys but collects nothing until it is
  enabled.
- `netlify deploy` uploads the folder you point it at and ignores `.gitignore`.
- An inherited, expired `NETLIFY_AUTH_TOKEN` overrides a fresh `netlify login`.
- Astro 7 no longer repairs malformed HTML in templates, and needs Node 22.23.4 or newer.

## References

| File | Read it when |
|---|---|
| [references/scraping.md](references/scraping.md) | choosing a crawler, blocked or JavaScript-heavy sites, rate limits |
| [references/brand-analysis.md](references/brand-analysis.md) | turning hints into tokens, contrast, fonts |
| [references/redesign-patterns.md](references/redesign-patterns.md) | page structure, navigation, motion, i18n and RTL |
| [references/accessibility.md](references/accessibility.md) | the WCAG 2.2 AA manual checklist |
| [references/seo-preservation.md](references/seo-preservation.md) | redirects, metadata, structured data, launch checks |
| [references/evidence.md](references/evidence.md) | screenshots and Lighthouse method, presenting results |
| [references/netlify-deploy.md](references/netlify-deploy.md) | config, forms, functions, deploy gotchas |
| [examples/orme-construction.md](examples/orme-construction.md) | a full run on the bundled demo site, with real outputs |
