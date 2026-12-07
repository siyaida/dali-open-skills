# Changelog

## 2.0.0 — 2026-12-07

- Rewritten as a ten-step workflow with a permission and scope gate before any crawl, and a
  confirmation gate before every deploy step.
- Tool-agnostic scraping: a local Playwright crawler (`crawl.mjs`) that follows robots.txt per
  RFC 9309, rate-limits, identifies itself and has a `--dry-run`; Firecrawl, Hyperbrowser,
  Playwright MCP and Claude in Chrome documented as optional alternatives.
- Asset rights tracked from the start (`assets.csv`, `rights=UNKNOWN`); unlicensed images
  become labelled placeholders instead of being re-hosted.
- New SEO preservation step: `seo-diff.mjs` accounts for every old URL, writes `_redirects`
  lines, and compares titles, descriptions, canonicals, `noindex`, `lang` and JSON-LD types.
- New before and after evidence: `screenshots.mjs` (three viewports), `lighthouse.mjs`
  (Lighthouse 13, median of runs), `a11y.mjs` (axe-core 4.14 with WCAG 2.2 A/AA tags, focus
  and 200% text checks) and `evidence.mjs` (Markdown and side-by-side HTML report).
- New `contrast.mjs` to check brand palettes against WCAG 2.2 AA before building.
- Replaced the single-page HTML scaffold with a tested Astro 7 + Tailwind CSS 4 starter
  (sitemap, JSON-LD, Netlify form, redirects, security headers, accessible menu).
- New `predeploy-check.mjs` that blocks secrets, `.env`, `.git`, `node_modules` and evidence
  folders from being uploaded; Netlify guidance updated for netlify-cli 27 (draft first,
  `--site` and `--dir` always, stale token and form-detection gotchas).
- Dropped the SPA catch-all redirect and the glassmorphism-first styling advice; patterns now
  start from content, accessibility and motion preferences.
- Added a runnable demo: a dated fixture site, a URL map and a worked example with real outputs.
