# Changelog

## 2.0.0 — 2026-12-07

- Renamed from a private recheck tool for five fixed product sites to `seo-geo-audit`, for any website.
- New `audit` mode: the first run of any URL creates a site config and a JSON baseline; no developer pack needed.
- One self-contained, standard-library checker (57 kinds of check) replaces five per-site scripts; checks
  have stable ids, so runs diff by `id@scope` instead of by regex-normalised labels.
- Ticket mapping kept and generalised: any backlog CSV with a `checks` column (ids, globs, `cat:`), page-bound
  rows via `target_url`, dependency-aware "next up", tickets fixed by checks, and unmapped failures.
- AI crawler list re-verified against vendor docs (OpenAI, Anthropic, Perplexity, Google, Microsoft, Apple,
  Common Crawl, Meta), with roles and an `ai_policy`; added the `__usage_ai-training` draft and Content-Signal lines.
- llms.txt checks follow the current llmstxt.org format (H1, summary, H2 link lists, Base URL); entity,
  citation and one-price checks added.
- The Arabic-first rule became a generic `locale` block (any primary language, RTL, script, twins, Accept-Language).
- Polite by default: honest User-Agent, sequential requests, delay, timeout, size caps, robots.txt respected
  when sampling, `--dry-run` that fetches and writes nothing.
- TLS preflight with a clear fix for the Windows root-certificate gap; `--insecure` opt-in.
- Offline self-test on a fictional fixture site; real smoke runs against example.com and two public sites.
