---
name: seo-geo-audit
description: >-
  Audits any website for classic SEO and GEO (readiness for AI search and AI assistants), stores the
  first run as a baseline, then rechecks against it and maps every failing check to a ticket in the
  user's backlog CSV, with a dated history and a Markdown report. Covers status codes, redirects,
  canonical, titles, headings, hreflang, sitemap, robots.txt, internal links, Open Graph, JSON-LD,
  server-rendered text, rough timings, AI crawler access (GPTBot, OAI-SearchBot, ClaudeBot,
  Claude-SearchBot, PerplexityBot, Google-Extended and more), llms.txt, entity markup, quotable facts,
  and optional language and one-price rules. Use when the user says "audit the SEO of this site",
  "is my site ready for AI search", "GEO audit", "check llms.txt and AI crawlers", "recheck the SEO
  fixes", "did the developers fix it", "SEO progress since the baseline" or "map SEO failures to tickets".
license: MIT
compatibility: >-
  Python 3.10+ standard library only, internet access to the audited site. No API keys and no spend.
  Works on Windows, macOS and Linux. Optional: certifi (used automatically if installed).
metadata:
  version: "2.0.0"
  last-verified: "2026-12-07"
---

# SEO & GEO audit

One script, two modes. `audit` runs 57 checks on a site and keeps the first run as its baseline.
`recheck` runs the same checks on the same URLs later, diffs them, maps failures to backlog tickets,
appends to `history.csv` and writes a report. Free, polite (one request at a time, 0.5 s apart), and
usually done in 15 to 60 seconds.

Script: `${CLAUDE_SKILL_DIR}/scripts/seo_geo_audit.py` (run `--help` for every flag).

## Workflow

### 1. Intake (ask once, in one message)

- The site URL, and whether the user owns it. Audit only sites the user owns or has permission to test;
  for anyone else's site keep it light (`--max-pages 3 --no-bot-probes`).
- Its languages and which one is primary (for example Arabic at `/`, English at `/en`).
- The price they publish, if any.
- A backlog CSV, if developers will work from tickets. If none exists, offer to draft one after the
  first audit.

### 2. Plan, then first audit

```bash
python "${CLAUDE_SKILL_DIR}/scripts/seo_geo_audit.py" audit https://www.site.example --dry-run
python "${CLAUDE_SKILL_DIR}/scripts/seo_geo_audit.py" audit https://www.site.example
```

The dry run prints the request count, User-Agent and output paths, and fetches and writes nothing. The
first real run creates `seo-geo-audits/sites/<slug>.json`, writes the baseline and a report under
`seo-geo-audits/<slug>/`. Use `--workspace` or `SEO_GEO_AUDIT_HOME` to keep audits elsewhere.
Set the tool timeout to at least 5 minutes.

### 3. Configure, then re-baseline

Edit `sites/<slug>.json` (read `references/site-config.md`): the money pages in `urls`,
`canonical_host` with or without `www.`, `forbidden_hosts` (staging or dead hosts), `brand_names`,
`locale`, `pricing`, `ai_policy`, `backlog_csv`. Then:

```bash
python "${CLAUDE_SKILL_DIR}/scripts/seo_geo_audit.py" audit --site <slug> --rebaseline
```

Re-baseline only when the scope changes, before the fixes start. Never re-baseline to hide a regression.

### 4. Recheck after fixes ship

```bash
python "${CLAUDE_SKILL_DIR}/scripts/seo_geo_audit.py" recheck --site <slug>
```

Same URLs as the baseline, so it compares like with like (`--resample` to take new sitemap pages).
Preview builds: add `--base https://preview.site.example` (domain checks are skipped). As a deploy gate:
add `--ci` (exit 1 on any regression).

### 5. Report to the user

Read the Markdown report first, then answer in this order:

1. One line: pass rate then and now, fixed count, regressed count.
2. **Regressions first**, each with its ticket.
3. What got fixed, by ticket. Tickets whose checks all pass now can be closed.
4. **Next up**: the three ready tickets from the report. Name any decision that blocks P0 work.
5. GEO in plain words: which AI crawlers can reach the site, llms.txt, entity markup, one price.
6. The report path and `history.csv`.

On a first audit with no backlog, group failures into 5 to 10 fixes in order of impact (indexability and
rendering, then canonical and hreflang, then AI crawler access, then entity markup and llms.txt, then the
rest) and offer to write them as a backlog CSV (`references/backlog-and-tickets.md`).

## Reading results correctly

- `info` is a policy choice (for example whether training crawlers are allowed), never a failure. Ask the
  owner what they want and set `ai_policy`.
- `ai.fetch.*` probes are indicative: real crawlers are verified by IP, so a CDN may treat them differently.
  A 403 on a crawler the robots.txt allows is still the most common hidden GEO blocker.
- Heuristic checks (`citations.facts`, `entity.about`, `entity.faq`) need a human look before they become tickets.
- `page.ttfb` and `page.weight` are one rough sample. For performance work use Lighthouse or field data.
- A page that 404s because it is not built yet fails `page.status`; bind it to its ticket with `target_url`.

## Gotchas this skill already handles

- **Windows TLS trust gap.** Windows adds some root certificates only when a native client first meets
  them, so Python can fail `CERTIFICATE_VERIFY_FAILED` on a healthy site. The script checks once before the
  run, retries with `certifi` if installed, and otherwise stops with the fix (open the site in a browser or
  `curl -I` it, then rerun). `--insecure` continues and reports it.
- **HTML fallbacks.** Single-page apps answer `/robots.txt`, `/llms.txt` and unknown URLs with the app
  shell and a 200. The script detects HTML bodies and soft 404s instead of trusting the status.
- **A 5xx robots.txt** is treated by Google as "disallow everything"; it is reported as such.
- **AI Overviews follow Googlebot and snippet rules**, not `Google-Extended`. `nosnippet` and
  `max-snippet:0` fail `page.snippets` because they remove the page from AI answers.
- **Language by header or toggle.** Crawlers send no `Accept-Language`; a client-side language switch or a
  header redirect hides every other language. `locale.accept-language` and `locale.twins` catch it.
- **Leaked hosts.** Staging or dead hosts in canonicals, links or robots.txt (`forbidden_hosts`).
- **Two prices live.** JSON-LD, the pricing page and llms.txt drift apart; AI answers quote the stale one.

## Optional paid follow-ups (ask first)

Rank tracking, AI-visibility prompts and keyword volumes need a paid data source (an SEO API or MCP the
user has). Only on request: name the tool, quote the price per call and the total, agree a spending cap,
and report the spend afterwards. Save raw answers next to the site's reports with the date in the name.

## Files

| File | Read it when |
|---|---|
| `references/checklist.md` | You need what a check tests, its category or its worst status |
| `references/ai-crawlers.md` | Advising on robots.txt for AI crawlers, or re-verifying crawler names |
| `references/site-config.md` | Editing a site config: locale, pricing, preview, skip_checks |
| `references/backlog-and-tickets.md` | Writing or mapping a backlog CSV |
| `sites/_template.json`, `sites/lumora.json` | Starting a config (Lumora is a fictional Arabic-first example) |
| `examples/` | Showing the user what a report looks like |
| `tests/selftest.py` | After editing the script: an offline audit-then-recheck on a local fixture site |
