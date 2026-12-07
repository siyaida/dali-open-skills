<!-- Real run against https://example.com on 2026-12-07 with: audit https://example.com --max-pages 2 --max-link-checks 3. -->
# SEO & GEO audit: example.com (https://example.com)

2026-12-07 10:00 · 1 pages · 23 requests

| Pass rate | Pass | Warn | Fail | Info | Skip |
|---|---|---|---|---|---|
| 62.3% | 38 | 13 | 10 | 7 | 5 |

This run is now the **baseline**. Run `recheck` after changes ship to see what moved.

## Failures (10)

- **FAIL** `page.canonical` `/`: missing
- **FAIL** `entity.organization`: no Organization (or subtype) in the homepage JSON-LD
- **FAIL** `page.description` `/`: missing
- **FAIL** `page.h1` `/`: 0 h1
- **FAIL** `https.redirect`: http:// answered 404
- **FAIL** `redirects.alt-hosts` `https://www.example.com`: HTTP 404 instead of a redirect (a duplicate site)
- **FAIL** `redirects.alt-hosts` `http://www.example.com`: HTTP 404 instead of a redirect (a duplicate site)
- **FAIL** `page.ssr-text` `/`: 156 visible characters without JavaScript (min 500)
- **FAIL** `robots.served`: HTTP 404: crawlers treat everything as allowed, but there is no Sitemap line and no stated AI-crawler policy
- **FAIL** `sitemap.valid`: https://example.com/sitemap.xml: HTTP 404

## Warnings (13)

- **WARN** `robots.sitemap-line`: no Sitemap: line
- **WARN** `https.hsts`: no HSTS header
- **WARN** `llms.present`: no llms.txt: HTTP 404
- **WARN** `page.heading-order` `/`: no headings
- **WARN** `page.og` `/`: missing or wrong: og:title, og:description, og:image (absolute https)
- **WARN** `page.jsonld` `/`: no JSON-LD
- **WARN** `entity.sameas`: 0 sameAs URLs
- **WARN** `entity.product`: no Product, SoftwareApplication or Service entity on sampled pages
- **WARN** `entity.about`: no about link on the homepage
- **WARN** `entity.faq`: no FAQ content found
- **WARN** `entity.contact`: no contact details or link
- **WARN** `citations.facts`: 0 sentences with specific numbers
- **WARN** `citations.freshness`: no page shows a date

## AI search readiness

| Crawler | Vendor | Role | robots.txt | Policy | Probe |
|---|---|---|---|---|---|
| [GPTBot](https://developers.openai.com/api/docs/bots) | OpenAI | training | allowed | any | 200 |
| [OAI-SearchBot](https://developers.openai.com/api/docs/bots) | OpenAI | search | allowed | allow | 200 |
| [ChatGPT-User](https://developers.openai.com/api/docs/bots) | OpenAI | user | allowed | allow | 200 |
| [ClaudeBot](https://support.claude.com/en/articles/8896518) | Anthropic | training | allowed | any | 200 |
| [Claude-SearchBot](https://support.claude.com/en/articles/8896518) | Anthropic | search | allowed | allow | 200 |
| [Claude-User](https://support.claude.com/en/articles/8896518) | Anthropic | user | allowed | allow | 200 |
| [PerplexityBot](https://docs.perplexity.ai/guides/bots) | Perplexity | search | allowed | allow | 200 |
| [Perplexity-User](https://docs.perplexity.ai/guides/bots) | Perplexity | user | allowed | allow | 200 |
| [Googlebot](https://developers.google.com/search/docs/crawling-indexing/google-common-crawlers) | Google | search | allowed | allow | 200 |
| [Google-Extended](https://developers.google.com/crawling/docs/google-extended) | Google | control | allowed | any | n/a |
| [bingbot](https://www.bing.com/bingbot.htm) | Microsoft | search | allowed | allow | 200 |
| [Applebot](https://support.apple.com/en-us/119829) | Apple | search | allowed | allow | 200 |
| [Applebot-Extended](https://support.apple.com/en-us/119829) | Apple | control | allowed | any | n/a |
| [CCBot](https://commoncrawl.org/ccbot) | Common Crawl | training | allowed | any | 200 |
| [meta-externalagent](https://developers.facebook.com/docs/sharing/webmasters/web-crawlers) | Meta | training | allowed | any | 200 |
| [meta-webindexer](https://developers.facebook.com/docs/sharing/webmasters/web-crawlers) | Meta | search | allowed | allow | 200 |
| [meta-externalfetcher](https://developers.facebook.com/docs/sharing/webmasters/web-crawlers) | Meta | user | allowed | allow | 200 |

- `ai.usage-signals`: info: none found
- `llms.present`: warn: no llms.txt: HTTP 404
- `entity.organization`: fail: no Organization (or subtype) in the homepage JSON-LD
- `entity.sameas`: warn: 0 sameAs URLs
- `citations.facts`: warn: 0 sentences with specific numbers

## All results

| Status | Check | Scope | Detail |
|---|---|---|---|
| fail | `page.canonical` | / | missing |
| fail | `entity.organization` | site | no Organization (or subtype) in the homepage JSON-LD |
| fail | `page.description` | / | missing |
| fail | `page.h1` | / | 0 h1 |
| fail | `https.redirect` | site | http:// answered 404 |
| fail | `redirects.alt-hosts` | http://www.example.com | HTTP 404 instead of a redirect (a duplicate site) |
| fail | `redirects.alt-hosts` | https://www.example.com | HTTP 404 instead of a redirect (a duplicate site) |
| fail | `page.ssr-text` | / | 156 visible characters without JavaScript (min 500) |
| fail | `robots.served` | site | HTTP 404: crawlers treat everything as allowed, but there is no Sitemap line and no stated AI-crawler policy |
| fail | `sitemap.valid` | site | https://example.com/sitemap.xml: HTTP 404 |

_…trimmed for this example: the real report lists all 73 results._

## How to read this

- Crawler probes send each bot's token from this machine. They are indicative: real crawlers are verified by IP, so a CDN may treat them differently. Confirm in your CDN bot settings and server logs.
- Timings are one sample from this machine. Use a lab tool (Lighthouse) or field data for real performance.
- llms.txt is a proposal, not a search-engine standard; it is a cheap, low-risk signal for AI tools.
- `citations.facts`, `entity.about` and `entity.faq` are heuristics. Read their details before filing work.
- Generated by seo-geo-audit 2.0.0. Statuses: pass, warn, fail, info (policy choice), skip (not applicable).
