# Website Redesigner

> A website URL goes in; a modern, accessible static rebuild that keeps its URLs and search
> metadata comes out, with before and after screenshots and scores to prove it.

Most redesigns are judged on looks and launched on hope: old URLs 404, structured data
disappears, the new orange button fails contrast, and nobody can say what actually improved.
This skill is a ten-step workflow (permission, crawl, measure, brand, plan, build,
accessibility, SEO, compare, deploy) with eight Node scripts (nothing to install beyond
Playwright, axe-core and Lighthouse) and an Astro 7 + Tailwind 4 starter, all run end to end
on a bundled demo site in December 2026.

## What you get

| Output | Detail |
|---|---|
| A polite crawl | `inventory.json` (every URL, title, description, canonical, `lang`, hreflang, headings, JSON-LD, forms), page text as Markdown, `assets.csv` with a rights column, `brand.json` hints. robots.txt per RFC 9309, rate-limited, dry-run first |
| Brand tokens that pass contrast | `contrast.mjs` checks every pairing against WCAG 2.2 AA before anything is built |
| A tested starter | `templates/astro-tailwind`: static Astro 7, Tailwind 4 tokens, sitemap, JSON-LD, Netlify form, `_redirects`, security headers, image placeholders for unlicensed photos |
| SEO preservation | `seo-diff.mjs`: every old URL kept, moved with a 301, or flagged; metadata and structured data compared; `_redirects` lines written for review |
| Accessibility evidence | `a11y.mjs`: axe-core with WCAG 2.2 A/AA rules, a keyboard focus check, 200% text check; plus a manual checklist |
| Before and after | Screenshots at 390, 768 and 1440 px, Lighthouse medians (mobile and desktop), one Markdown report and one side-by-side HTML page |
| A safe deploy path | `predeploy-check.mjs` blocks secrets and stray folders; Netlify draft first, production only on a yes |

## Example

You say: *"Redesign our company site, orme-construction.example. Keep the URLs that matter and
show me what improved."*

Claude confirms ownership and scope, dry-runs then crawls 6 pages (skipping `/admin/` as
robots.txt asks), captures the "before", builds the new site from the starter with the brand
tokens, maps five old `.html` URLs to their new homes, and reports: accessibility 64 to 100 on
the home page, SEO 83 to 100, best practices 92 to 100, zero axe violations (from two or three
serious or critical per page), zero URLs lost. Full run with real outputs:
[examples/orme-construction.md](examples/orme-construction.md).

## Requirements

- Node.js 22.19+ for Lighthouse 13; 22.23.4+ (24 LTS recommended) for Astro 7. npm.
- Per project: `npm i -D playwright axe-core lighthouse@13 && npx playwright install chromium`.
- Optional: Firecrawl, Hyperbrowser or Playwright MCP servers; Claude in Chrome; a Netlify
  account and netlify-cli 27 for deploys.
- No API keys and no paid services on the default path. A small site (under 25 pages) takes
  a day: about an hour of crawling and measuring, the rest is design and content work.

## Install

```
/plugin install web-builds@dali-open-skills
```

Manual: copy `skills/website-redesigner` to `~/.claude/skills/`.

## How it works

0. **Permission gate**: whose site, which pages, which images you hold rights to.
1. **Crawl** with local Playwright (or an MCP scraper), robots-aware and rate-limited.
2. **Capture the before**: screenshots, Lighthouse, axe.
3. **Brand**: tokens from the guide and the crawl hints, contrast-checked.
4. **Plan**: page outlines, URL map, asset rights and placeholder list.
5. **Build** from the Astro starter (or Next.js static export, or plain HTML).
6. **Accessibility**: automated WCAG 2.2 A/AA checks, then the manual list.
7. **SEO**: every old URL accounted for; metadata, canonicals, JSON-LD, sitemap.
8. **Compare**: the same pages after, one report with deltas.
9. **Deploy** (optional): pre-deploy check, Netlify draft, production on confirmation.

## Gotchas it already knows

- A `robots.txt` that answers 5xx means "disallow everything" (RFC 9309), so the crawl stops.
- Bright brand accents fail as text (`#E8732A` is 3.04:1 on white): fills only, plus a darker
  shade for links.
- Locally served static pages score 100 on performance before and after; the real gains show
  in accessibility, best practices and SEO, and performance must be measured on a real host.
- URLs that appear only in the sitemap still need a home or a redirect.
- Netlify skips a `_redirects` rule if a file exists at the old path (unless forced with `!`).
- New Netlify sites have form detection off; forms collect nothing until it is enabled.
- `netlify deploy` uploads whatever folder it is given and ignores `.gitignore`.
- An old `NETLIFY_AUTH_TOKEN` in the environment overrides a fresh `netlify login`.
- Astro 7 needs Node 22.23.4+ and no longer repairs malformed HTML in templates.

## Limits

- It does not take images, fonts or copy it has no rights to: unlicensed images become
  placeholders listed for the owner to replace.
- No logins, paywalls or bot-protection bypasses; such content comes from the owner.
- Automated accessibility checks cover only part of WCAG; the manual checklist is required
  before calling a site accessible.
- Lab scores are not real-user data. Search rankings after launch depend on more than the
  redirects and metadata it checks.
- Versions are pinned as of 2026-12-07; re-run `npm view` before starting.

## Origin

Distilled from client website redesigns and the deploy mistakes made along the way, then
rewritten tool-agnostic and re-verified in December 2026. Examples use the fictional company
Orme Construction.
