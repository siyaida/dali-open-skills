<!-- Produced by tests/selftest.py: the fictional Lumora site served locally, v1 = baseline, v2 = recheck. -->
# SEO & GEO recheck: Lumora (https://lumora.example)

2026-12-07 10:01 · 5 pages · 28 requests · fetched from preview base http://127.0.0.1:49678 (domain checks skipped)

Compared with the baseline of 2026-12-07, on the same URLs.

| | Baseline | Now |
|---|---|---|
| Pass rate | 86.1% | 89.8% |
| Pass / warn / fail | 105 / 12 / 5 | 114 / 9 / 4 |
| Fixed since baseline | | 6 |
| Regressed | | 2 |

## Regressions: fix these first

- **FAIL** `locale.lang-matches` `/en`: lang='ar', expected en → **LUM-003** Arabic at / and English twins at /en with hreflang and x-default
- **FAIL** `locale.twins` `/en`: lang='ar' → **LUM-003** Arabic at / and English twins at /en with hreflang and x-default

## Fixed since the baseline

- **PASS** `ai.robots.Claude-SearchBot`: allowed (* group); policy allow; indexes pages for AI search answers → **LUM-004** Let AI search and AI assistant crawlers in
- **PASS** `llms.present`: HTTP 200, text/plain; charset=utf-8 → **LUM-006** Publish /llms.txt
- **PASS** `page.hreflang` `/`: ar, en, x-default → **LUM-003** Arabic at / and English twins at /en with hreflang and x-default
- **PASS** `page.hreflang` `/en`: ar, en, x-default → **LUM-003** Arabic at / and English twins at /en with hreflang and x-default
- **PASS** `leak.forbidden-hosts`: none of 1 hosts found → **LUM-009** Remove links to the staging host
- **PASS** `price.consistency`: JSON-LD /: 29, 99; text /pricing: 29, 99; llms.txt: 29, 99 → **LUM-007** One price everywhere

## Open tickets with failing checks (backlog order)

| Ticket | Priority | Phase | Title | Failing | Checks | Blocked by |
|---|---|---|---|---|---|---|
| LUM-003 | P0 | Week 1 · Plumbing | Arabic at / and English twins at /en with hreflang and x-default | 4 (2 fail) | locale.lang-matches, locale.twins, page.hreflang | — |
| LUM-004 | P0 | Week 1 · Plumbing | Let AI search and AI assistant crawlers in | 1 (0 fail) | ai.fetch.PerplexityBot | — |
| LUM-002 | P1 | Weeks 2-4 · Head | Titles and meta descriptions on every template | 2 (1 fail) | page.description, page.title | — |
| LUM-005 | P1 | Weeks 2-4 · Entity | Organization JSON-LD with logo and sameAs | 4 (0 fail) | entity.organization, entity.sameas, page.jsonld | — |
| LUM-008 | P2 | Weeks 4-8 · Pages | Build the blog | 1 (1 fail) | page.status | LUM-002 (open) |

**Next up** (open, nothing blocking): LUM-003 Arabic at / and English twins at /en with hreflang and x-default, LUM-004 Let AI search and AI assistant crawlers in, LUM-002 Titles and meta descriptions on every template

**Tickets whose checks all pass now:** LUM-006, LUM-007, LUM-009 (close them if the work is done)

## Failing checks with no ticket (1)

- **WARN** `citations.freshness`: no page shows a date

## AI search readiness

| Crawler | Vendor | Role | robots.txt | Policy | Probe |
|---|---|---|---|---|---|
| [GPTBot](https://developers.openai.com/api/docs/bots) | OpenAI | training | blocked | any | 200 |
| [OAI-SearchBot](https://developers.openai.com/api/docs/bots) | OpenAI | search | allowed | allow | 200 |
| [ChatGPT-User](https://developers.openai.com/api/docs/bots) | OpenAI | user | allowed | allow | 200 |
| [ClaudeBot](https://support.claude.com/en/articles/8896518) | Anthropic | training | allowed | any | 200 |
| [Claude-SearchBot](https://support.claude.com/en/articles/8896518) | Anthropic | search | allowed | allow | 200 |
| [Claude-User](https://support.claude.com/en/articles/8896518) | Anthropic | user | allowed | allow | 200 |
| [PerplexityBot](https://docs.perplexity.ai/guides/bots) | Perplexity | search | allowed | allow | 403 |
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

- `ai.usage-signals`: info: Content-Signal: search=yes, ai-input=yes, ai-train=no
- `llms.present`: pass: HTTP 200, text/plain; charset=utf-8
- `entity.organization`: warn: Organization 'Lumora'; missing logo
- `entity.sameas`: warn: 0 sameAs URLs
- `citations.facts`: pass: 3 sentences with specific numbers, e.g. 'أطلقنا 12 منتجًا مع عملائنا منذ عام 2021، وأغلبها يعمل اليوم في بيئة الإنتاج.'

## All results

| Status | Check | Scope | Detail |
|---|---|---|---|
| fail | `page.description` | /about | missing |
| fail | `locale.lang-matches` | /en | lang='ar', expected en |
| fail | `locale.twins` | /en | lang='ar' |
| fail | `page.status` | /blog | HTTP 404 |
| warn | `ai.fetch.PerplexityBot` | site | HTTP 403; a CDN or WAF may be blocking this token. Real crawlers come from verified IPs: confirm in your bot settings and server logs |
| warn | `citations.freshness` | site | no page shows a date |
| warn | `entity.organization` | site | Organization 'Lumora'; missing logo |
| warn | `entity.sameas` | site | 0 sameAs URLs |
| warn | `page.title` | /en | 86 chars: 'Lumora \| An independent AI product studio for product teams that ship ' |
| warn | `page.hreflang` | /about | no hreflang; the config lists 2 languages (fine only if this page has no translation) |
| warn | `page.hreflang` | /pricing | no en (fine only if no such twin exists) |
| warn | `page.jsonld` | /about | no JSON-LD |

_…trimmed for this example: the real report lists all 140 results._

## How to read this

- Crawler probes send each bot's token from this machine. They are indicative: real crawlers are verified by IP, so a CDN may treat them differently. Confirm in your CDN bot settings and server logs.
- Timings are one sample from this machine. Use a lab tool (Lighthouse) or field data for real performance.
- llms.txt is a proposal, not a search-engine standard; it is a cheap, low-risk signal for AI tools.
- `citations.facts`, `entity.about` and `entity.faq` are heuristics. Read their details before filing work.
- Generated by seo-geo-audit 2.0.0. Statuses: pass, warn, fail, info (policy choice), skip (not applicable).
