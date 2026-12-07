# Scraping the current site

Read this when choosing a crawler, when a site blocks headless browsers or renders content the
crawl misses, or when you need to explain the crawl rules to the site owner.

## Rules that do not bend

- **Permission first.** Crawl a site only for its owner or with the owner's permission
  (Step 0). For a cold pitch, capture at most the home page and two key pages, by hand, and
  keep the result private.
- **robots.txt** is followed per RFC 9309: the group for our token (`site-redesign-audit`) if
  one exists, otherwise `*`; the longest matching rule wins; `Allow` wins a tie; `*` and `$`
  work as wildcards. A `robots.txt` that answers 4xx means no rules. One that answers 5xx or
  cannot be reached means "disallow everything", and `crawl.mjs` stops.
- **Rate**: one request at a time, at least 1.5 s apart, longer if `Crawl-delay` says so.
  Do not run several crawlers against the same site in parallel.
- **Identify yourself**: `crawl.mjs` appends `site-redesign-audit/2.0 (+contact)` to the
  browser User-Agent. Pass `--contact` with a way to reach you.
- **No logins, no paywalls, no forms submitted.** Content behind a login comes from the owner
  as an export, not from a crawl.
- **Assets are listed, not taken.** Every image starts as `rights=UNKNOWN` in `assets.csv`.
  Download (`--download-assets`) only from a site whose images the owner holds rights to, and
  still check stock-photo licences: a licence for the old site may not cover a new one.

## Which tool

| Tool | Use it when | Cost and setup |
|---|---|---|
| `scripts/crawl.mjs` (local Playwright) | Default. Full inventory, robots-aware, repeatable | Free. `npm i -D playwright && npx playwright install chromium` |
| `npx playwright` / Playwright MCP (`@playwright/mcp`) | You want Claude to look at one page interactively | Free, local |
| Firecrawl MCP (`firecrawl-mcp`) | Large sites, clean Markdown at scale, sites that block plain headless Chromium | Hosted service with an API key (`FIRECRAWL_API_KEY`); check its pricing first |
| Hyperbrowser MCP (`hyperbrowser-mcp`) | Sites behind bot protection, where a managed browser gets through | Hosted service with an API key (`HYPERBROWSER_API_KEY`); check its pricing first |
| Claude in Chrome | A single page that only renders in a real, logged-out browser session | Uses your own browser: never crawl with it while logged in to the site |

Whatever the tool, end with the same files `crawl.mjs` writes (`inventory.json`, `assets.csv`,
`pages/*.md`), so the later steps work unchanged. A hosted scraper's output can be converted
with a short script; keep the robots and rate rules even when the service would let you skip
them.

Package versions checked on 2026-12-07: playwright 1.65.2, @playwright/mcp 0.0.86,
firecrawl-mcp 3.42.0, hyperbrowser-mcp 1.0.25.

## crawl.mjs options

| Option | Default | Notes |
|---|---|---|
| `--url` | required | Start page. Only its origin is crawled. |
| `--out` | `redesign/source` | |
| `--max-pages` | 25 | Raise for a full migration; each page costs at least one delay |
| `--delay` | 1500 ms | A larger robots `Crawl-delay` wins |
| `--contact` | none | Added to the User-Agent |
| `--dry-run` | off | Reads robots and sitemaps, prints the plan, writes nothing |
| `--download-assets` | off | Only with rights |
| `--ignore-robots` | off | Only with the owner's written permission; recorded |
| `--timeout` | 30000 ms | Per navigation |

## What the inventory holds

Per page: requested and final URL, status, title, meta description, robots meta, canonical,
`lang`, Open Graph, hreflang alternates, H1s and the H1 to H3 outline, JSON-LD (raw and
types), links, images with alt text and natural size, background images, forms (action,
method, field names), word count and page text (in `pages/<slug>.md`).

Site level: robots status and the rules applied, sitemap URLs, URLs in the sitemap that were
not crawled (`notCrawled`), skipped URLs with the reason.

## When the crawl misses content

- **Content appears on scroll or click** (tabs, accordions, "load more"): open those pages
  with Playwright MCP or Claude in Chrome and copy the text into `pages/<slug>.md` by hand.
- **Single-page app with hash routes** (`/#/about`): the hash is stripped as the same page.
  List the routes by hand and capture each with `screenshots.mjs --url`.
- **Bot protection** answers 403 or a challenge page: stop. Ask the owner to allow-list your
  User-Agent or IP, or to export the content. Do not rotate User-Agents or proxies to get past it.
- **PDFs and documents** are listed as `file` assets, not parsed. Ask the owner which ones the
  new site keeps; each kept file keeps its URL or gets a redirect.
- **Very large sites**: crawl a representative sample (every template once, the top pages by
  traffic from the owner's analytics), then build the URL map from the full sitemap.
