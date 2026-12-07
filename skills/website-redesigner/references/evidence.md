# Before and after evidence

Read this when choosing which pages to measure, when Lighthouse scores look noisy or
surprising, or when presenting the comparison to the owner.

## What to capture

| Evidence | Script | Default |
|---|---|---|
| Full-page screenshots | `screenshots.mjs` | mobile 390 x 844, tablet 768 x 1024, desktop 1440 x 900; up to 10 pages |
| Lighthouse scores and metrics | `lighthouse.mjs` | mobile and desktop, 3 runs each, median kept; up to 5 pages |
| Accessibility violations | `a11y.mjs` | mobile and desktop, WCAG 2.2 A/AA tags; up to 10 pages |
| SEO preservation | `seo-diff.mjs` | every old URL |
| Combined report | `evidence.mjs` | `report.md` (tables) and `report.html` (screenshots side by side) |

Pick pages that matter: the home page, one page of each template (service, project, article,
contact), and the top pages by traffic. The same pages before and after: pass `--base` and
`--map` for the "after" runs so moved pages are measured at their new address.

## Rules for a fair comparison

- **Capture "before" first**, right after the crawl, before anyone touches the live site.
- **Same machine, same browser, same settings, same network** for both runs. Lighthouse is
  sensitive to CPU load: close heavy apps and do not run two audits at once.
- **Three runs or more**, median kept (the script sorts by performance score). Five runs for
  numbers that will be quoted.
- **Compare like with like.** The old site measured on its live host against the new site on
  `localhost` flatters the new site: no network, no CDN, no third-party scripts. Either compare
  live old against a draft deploy of the new, or local against local, and say which.
- **Lighthouse versions must match** (`summary.json` records `lighthouseVersion`).

## Reading the results

- **Performance at 100 on both sides** is normal for small static pages served locally. The
  visible gains of a redesign are then in accessibility, best practices and SEO; performance
  differences appear on a real host and a throttled mobile profile.
- **LCP, CLS and TBT** tell more than the performance score. Changes under about 0.1 s in LCP
  are noise.
- **Accessibility 100** means no automated failures, not an accessible site. Pair it with the
  manual checklist.
- **SEO 100** means the basics are present (title, description, crawlable links, valid
  `hreflang`, status code), not that rankings will hold. The SEO preservation report covers
  that.
- Lab data is not field data. If the owner has real-user data (Chrome UX Report, analytics with
  Web Vitals), compare that a month after launch.

## Presenting

- Lead with the table from `report.md`, deltas marked ▲ (better) and ▼ (worse). Keep the
  rows that did not change: they show nothing was hidden.
- Then two or three screenshot pairs from `report.html`, mobile first.
- Then the accessibility counts (critical and serious violations before and after) and the SEO
  summary (kept, moved, missing).
- Say what was not measured (real-user data, other browsers, screen readers beyond the one
  used) and anything that got worse, with the reason.

## Lighthouse options used

`lighthouse.mjs` runs the Lighthouse CLI with `--output=json`,
`--only-categories=performance,accessibility,best-practices,seo`, `--quiet`,
`--chrome-flags=--headless=new`, and `--form-factor=mobile` (mobile throttling) or
`--preset=desktop`. Chromium comes from `--chrome-path`, then `CHROME_PATH`, then Playwright's
Chromium. Lighthouse 13 needs Node 22.19 or newer.

## Sources

- Lighthouse: https://developer.chrome.com/docs/lighthouse/overview
- Score variability: https://github.com/GoogleChrome/lighthouse/blob/main/docs/variability.md
