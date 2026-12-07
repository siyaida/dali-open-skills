# Checklist

Every check the script runs, generated from the script with `python scripts/seo_geo_audit.py checks --markdown`.
Regenerate this table after you add a check.

**Statuses.** `pass`; `warn` (worth fixing, rarely urgent); `fail` (blocks indexing, ranking or citation);
`info` (a policy choice, never scored); `skip` (not applicable, or turned off in `skip_checks`).
**Pass rate** = pass / (pass + warn + fail).
**Scope.** `site` for site-wide checks; a path such as `/pricing` for page checks; a host for alternate-host checks.
Results are compared run to run by `id@scope`, so keep ids stable.

**Why these, for GEO.** AI search answers are built from pages that crawlers could fetch, that have
real text in the server HTML, and that say clearly who the company is and what it sells. So the GEO block
checks crawler access (robots.txt and a live probe per crawler), llms.txt, entity markup
(Organization, sameAs, Product or Service, about, FAQ, contact) and quotable facts with dates. The
classic block is still the base: a page that is not indexable, not canonical or empty without JavaScript
is invisible to both.

| Check | Category | Worst status | What it tests |
|---|---|---|---|
| `robots.served` | robots | fail | robots.txt answers 200 as text/plain, not an HTML fallback page |
| `robots.sitemap-line` | robots | warn | robots.txt has a Sitemap: line with an absolute URL |
| `robots.not-blocking-all` | robots | fail | the * group does not Disallow: / (the whole site) |
| `robots.one-star-group` | robots | warn | exactly one User-agent: * group |
| `sitemap.valid` | sitemap | fail | sitemap.xml (or the robots.txt Sitemap URL) parses and lists URLs |
| `sitemap.same-host` | sitemap | fail | every sitemap URL is on the canonical host |
| `sitemap.lastmod` | sitemap | warn | every sitemap URL has a lastmod date |
| `sitemap.urls-resolve` | sitemap | fail | sampled sitemap URLs answer 200 without a redirect |
| `status.real-404` | status | fail | an unknown URL returns 404 or 410, not 200 (soft 404) |
| `https.redirect` | https | fail | http:// answers one 301/308 to the same path on https:// |
| `https.certificate` | https | fail | the TLS certificate chain verifies (checked once before the run) |
| `https.hsts` | https | warn | Strict-Transport-Security header on the https homepage |
| `redirects.alt-hosts` | redirects | fail | each alternate host (www or apex) answers one 301/308 to the canonical host, same path and query |
| `redirects.home-direct` | redirects | warn | the canonical homepage answers 200 directly, no redirect chain |
| `leak.forbidden-hosts` | leak | fail | no staging, dev or dead host from the config appears in HTML, robots.txt, sitemap or llms.txt |
| `ai.robots.*` | ai-crawlers | fail | robots.txt policy for this AI crawler matches the site's ai_policy |
| `ai.fetch.*` | ai-crawlers | warn | a request carrying this crawler's token gets 200 (indicative: real bots are verified by IP) |
| `ai.usage-signals` | ai-crawlers | info | AI-usage signals in robots.txt (Content-Signal lines, __usage_ai-training group) |
| `llms.present` | llms | warn | /llms.txt answers 200 as text/markdown or text/plain, not the HTML app shell |
| `llms.h1` | llms | warn | llms.txt starts with an H1 (# Name), the only required section |
| `llms.summary` | llms | warn | llms.txt has a > blockquote summary |
| `llms.links` | llms | warn | llms.txt lists markdown links under H2 sections and sampled links resolve |
| `llms.brand` | llms | warn | llms.txt names the brand (every entry in brand_names) |
| `entity.organization` | entity | fail | homepage JSON-LD has an Organization (or subtype) with name, url and logo |
| `entity.sameas` | entity | warn | the Organization lists 2+ sameAs profile URLs |
| `entity.product` | entity | warn | a Product, SoftwareApplication or Service entity appears on a sampled page |
| `entity.about` | entity | warn | the homepage links to an about page |
| `entity.faq` | entity | warn | FAQ content exists (FAQPage JSON-LD, a FAQ link or a visible FAQ section) |
| `entity.contact` | entity | warn | contact details are machine-readable or a contact page is linked |
| `citations.facts` | citations | warn | homepage text has specific, quotable facts (sentences with numbers); heuristic |
| `citations.freshness` | citations | warn | sampled pages expose a date (dateModified, datePublished, <time> or 'updated' text) |
| `hreflang.reciprocal` | hreflang | warn | hreflang links between sampled pages point back to each other |
| `links.internal` | links | fail | sampled internal links do not return 4xx/5xx |
| `page.status` | status | fail | the page answers 200 directly |
| `page.indexable` | head | fail | no noindex in meta robots or X-Robots-Tag |
| `page.snippets` | head | fail | no nosnippet or max-snippet:0 (both keep the page out of AI answers and AI Overviews) |
| `page.title` | head | fail | one <title>, 10 to 65 characters |
| `page.description` | head | fail | meta description, 50 to 170 characters |
| `page.h1` | headings | fail | exactly one <h1> |
| `page.heading-order` | headings | warn | no skipped heading levels (h2 straight to h4) |
| `page.canonical` | canonical | fail | one absolute canonical on the canonical host, pointing at this page |
| `page.lang` | locale | fail | <html lang> is set |
| `page.og` | og | warn | og:title, og:description, absolute https og:image, og:url equal to the canonical |
| `page.jsonld` | jsonld | fail | JSON-LD present; every block parses and has @context and @type |
| `page.hreflang` | hreflang | fail | hreflang set is complete: every configured language, x-default, this URL, absolute URLs |
| `page.ssr-text` | rendering | fail | enough visible text in the server HTML, without JavaScript (min_text) |
| `page.img-alt` | a11y | warn | every <img> has an alt attribute |
| `page.mixed-content` | https | warn | no http:// scripts, styles, images or frames on an https page |
| `page.weight` | performance | warn | HTML under 500 KB uncompressed; script count reported |
| `page.ttfb` | performance | warn | time to first byte under 800 ms from this machine (one rough sample) |
| `locale.primary-at-root` | locale | fail | the primary language is served at / |
| `locale.lang-matches` | locale | fail | <html lang> matches the language configured for this path |
| `locale.dir` | locale | fail | right-to-left languages have dir="rtl" |
| `locale.script` | locale | fail | the text and meta description are mostly in the script of the page's language |
| `locale.twins` | locale | fail | each secondary language has its own real page at its prefix |
| `locale.accept-language` | locale | warn | / serves the same language whatever the Accept-Language header |
| `price.consistency` | price | fail | prices in JSON-LD, pricing pages and llms.txt match the expected price list |

## Heuristics (read the detail before filing work)

- `citations.facts` counts homepage sentences of 30 to 300 characters that contain a digit.
- `entity.about`, `entity.faq`, `entity.contact` look for links and headings in English, Arabic, French,
  German, Spanish and Italian. Add `skip_checks` for any that do not apply to the site.
- `locale.script` compares letters by script (Arabic, Hebrew, Cyrillic, Latin). It cannot tell French from English.
- `price.consistency` reads amounts next to the configured currency tokens. "$1M raised" next to a price
  table will show up as a price; the detail lists every amount so a person can judge.
- `page.ttfb` is one request from your machine, DNS and TLS included on the first hit. Use Lighthouse or
  field data (Chrome UX Report) for performance decisions.
