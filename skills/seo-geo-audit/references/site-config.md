# Site config (`sites/<slug>.json`)

`audit <URL>` writes a starter config into the workspace (`./seo-geo-audits/sites/<slug>.json`) the first
time. Edit it, then run `audit --site <slug> --rebaseline` so the baseline reflects the real scope.
`sites/_template.json` and `sites/lumora.json` in the skill are full examples. Relative paths in a
config (the backlog CSV) are read relative to the config file.

| Key | Default | What it does |
|---|---|---|
| `name` | host | Display name in reports |
| `canonical_host` | from the URL | The one origin every canonical, sitemap URL and hreflang should use. Include `www.` if that is the real one |
| `urls` | `["/"]` | Paths always sampled. Put the money pages here: home, pricing, product, a blog post, each language's home |
| `sitemap_sample` | 3 | Extra paths picked evenly from the sitemap |
| `max_pages` | 8 | Cap on sampled pages (`--max-pages` overrides) |
| `min_text` | 500 | Visible characters required in the server HTML, without JavaScript |
| `brand_names` | `[]` | Names llms.txt must contain, in every script you use (`["Lumora", "لومورا"]`) |
| `forbidden_hosts` | `[]` | Staging, dev, preview or dead hosts that must never appear in public HTML, robots.txt, sitemap or llms.txt |
| `alt_hosts` | derived | Hosts that must 301 to the canonical host. `null` means the www/apex twin over https and http |
| `ai_policy` | search allow, user allow, training any | Per role: `allow`, `block` or `any` (report only). See `ai-crawlers.md` |
| `locale` | `null` | Language rules, below |
| `pricing` | `null` | One-price rule, below |
| `backlog_csv` | `null` | Backlog to map failures to tickets. See `backlog-and-tickets.md` |
| `ticket_map` | `{}` | Fallback `{"pattern": "TICKET"}` when you have no CSV: `{"robots.*": "SEO-7", "cat:head": "SEO-12"}` |
| `skip_checks` | `[]` | Check ids or globs to report as `skip`, e.g. `["entity.product", "page.img-alt"]` |

## `locale`: primary language and twins

```json
"locale": {
  "primary_language": "ar",
  "languages": [
    {"code": "ar", "prefix": "/", "dir": "rtl"},
    {"code": "en", "prefix": "/en", "dir": "ltr"}
  ],
  "check_accept_language": true
}
```

This is the **Arabic-first** rule used for Gulf audiences: Arabic at `/` (and `x-default`), English twins
under `/en`. The same block expresses any primary-language rule: French-first is
`[{"code": "fr", "prefix": "/"}, {"code": "en", "prefix": "/en"}]`; an English-only site has no `locale`.

What it adds: `locale.primary-at-root`, `locale.lang-matches` and `locale.dir` per page (expected values
come from the longest matching prefix), `locale.script` (text and meta description in the right script),
`locale.twins` (each prefix serves its own page, not the same text), and `locale.accept-language`.

Why the last one matters: crawlers send no language preference. A site that switches language by
`Accept-Language`, by IP, or by a client-side toggle stored in `localStorage` shows crawlers one language
only. Every language needs its own URL, linked with hreflang.

## `pricing`: one price everywhere

```json
"pricing": {"currency": "USD", "expected": [29, 99], "pages": ["/pricing"], "tokens": ["$", "USD"]}
```

Prices are read from JSON-LD offers (`price`, `lowPrice`, `highPrice`) on sampled pages, from the visible text
of `pages`, and from llms.txt. With `expected`, any other amount fails. Without it, the check fails when two
sources share no price (two price lists are live). AI answers quote whichever price they saw last, so a
stale llms.txt or JSON-LD price is a real problem. `tokens` defaults by currency (USD, EUR, GBP, SAR, AED,
QAR, KWD, EGP, MAD, INR); include `0` in `expected` if there is a free tier.

## Preview and staging

`--base https://preview.your-site.example` fetches from a preview build while still judging canonicals,
hreflang and sitemap URLs against `canonical_host`. Domain checks (http to https, www, HSTS) are skipped.
Use it as a deploy gate with `--ci`.
