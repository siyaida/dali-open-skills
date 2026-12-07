# SEO & GEO Audit

> Any website URL in; a baseline, then dated rechecks that say what was fixed, what regressed and which ticket is next.

Most SEO audits are one-off PDFs that nobody re-runs. This skill keeps the first audit as a baseline and
rechecks against it, so a team sees progress check by check and every failure points at the ticket that
fixes it. It also covers what classic audits miss: whether AI search crawlers can actually reach the site,
llms.txt, entity markup that lets assistants say who you are, and one consistent price.

## What you get

| Output | What it is |
|---|---|
| `seo-geo-audits/<slug>/reports/<stamp>-audit.md` | Failures, warnings, an AI-crawler table and every result |
| `seo-geo-audits/<slug>/reports/<stamp>-recheck.md` | Regressions first, fixes, open tickets in backlog order, "next up", unmapped failures |
| `seo-geo-audits/<slug>/baseline.json`, `runs/*.json` | The same data, machine-readable |
| `seo-geo-audits/<slug>/history.csv` | One row per run: pass rate, fixed, regressed |
| `seo-geo-audits/sites/<slug>.json` | The site config: URLs, languages, price, backlog CSV |

57 kinds of check in four blocks: classic SEO (status, redirects, canonical, head, headings, hreflang,
sitemap, robots.txt, links, Open Graph, JSON-LD, text without JavaScript, rough timings), GEO (17 AI
crawlers by robots.txt and live probe, AI-usage signals, llms.txt, Organization and sameAs, product, about,
FAQ, contact, quotable facts, dates), locale (primary language at `/`, `lang`, `dir`, script, twins,
Accept-Language) and one price.

## Example

> "Audit lumora.example for SEO and AI search. Arabic is primary, English is at /en, our prices are $29 and $99. Here is our backlog."

Claude runs a dry run, then the audit, edits the site config (languages, price, the backlog CSV), and
re-baselines. Two weeks later, "recheck Lumora" gives:

```
Since baseline: 6 fixed, 2 regressed
Regressions: locale.lang-matches /en (lang='ar', expected en) → LUM-003
Next up: LUM-003, LUM-004, LUM-002
```

See [examples/lumora-recheck-report.md](examples/lumora-recheck-report.md) (fictional site, produced by the
self-test) and [examples/example-com-audit-report.md](examples/example-com-audit-report.md) (a real run).

## Requirements

- Python 3.10 or newer, standard library only. Windows, macOS or Linux.
- Internet access to the site. No API keys, no cost.
- About 25 to 60 requests per run, one at a time; 15 to 60 seconds.

## Install

- Plugin: `/plugin install growth-and-ops@dali-open-skills`
- Manual: copy `skills/seo-geo-audit` to `~/.claude/skills/`

## How it works

```
audit <URL>  ──► robots.txt · sitemap · 404 probe · http/www/HSTS · 17 crawler probes · llms.txt
             ──► sampled pages: head, canonical, hreflang, JSON-LD, text without JS, links, timings
             ──► site-wide: entity, citations, leaks, locale, one price      ──► baseline.json + report
recheck      ──► same URLs ──► diff vs baseline ──► failures → backlog tickets ──► report + history.csv
```

## Gotchas it already knows

- Windows Python can fail TLS on healthy sites until Windows fetches a root certificate; the script checks
  once, retries with certifi, and tells you the fix instead of reporting 40 false failures.
- Single-page apps answer `/robots.txt`, `/llms.txt` and unknown URLs with the HTML shell and a 200.
- A 5xx robots.txt means "disallow everything" to Google.
- Blocking `Google-Extended` does not remove you from AI Overviews; `nosnippet` does, and it hurts.
- robots.txt allows an AI crawler while the CDN answers it 403; the live probe shows it.
- A language switched by header or client-side toggle shows crawlers one language only.
- Staging hosts leak into canonicals, links and robots.txt.
- JSON-LD, the pricing page and llms.txt quote different prices; assistants repeat the stale one.

## Limits

- It samples pages (8 by default); it is not a full crawler.
- Crawler probes come from your IP, so they are indicative; confirm in CDN settings and server logs.
- No rankings, traffic or AI-visibility data: those need a paid data source.
- Timings are one rough sample, not Lighthouse or field data.
- Some checks are heuristics (facts, about, FAQ) and say so.

## Origin

Distilled from recheck runs on five production product sites against their developer-pack baselines,
generalised to any site. Examples use the fictional brand Lumora.
