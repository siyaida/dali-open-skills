# Changelog

## 2.0.0 — 2026-12-07

- CRM URL, workspace, owner and field IDs, credit cap and geography moved into
  `bridge.config.example.json`; the fixed single-country rule became a configurable **default
  market** with the same discipline (filter at search, skip before enrich, drop before seed, hold
  unknowns, expand only on explicit request).
- New cross-platform `scripts/bridge.py` (Python stdlib) replaces the PowerShell helpers:
  `check-config`, `estimate`, `apollo-search`, `apollo-enrich` (hard credit cap), `crm-snapshot`,
  `plan` (offline preview), `apply` (needs `--yes`, live re-check before each create, ID log).
- Fixed: the old preview mode still called Apollo enrichment (spent credits); a found existing person
  was created again unless an extra switch was set; organization enrichment used POST (docs: GET);
  people search used a non-existent domain parameter (now `q_organization_domains_list[]`).
- Added written dedupe rules: normalized domain, LinkedIn and email matching, never company-by-name,
  in-batch duplicates, fill-empty updates.
- Re-verified Apollo (MCP endpoint, OAuth vs master key, credit costs, `poll_only` for phone reveal,
  people search no longer strictly needing a master key) and Twenty (MCP default, meta and direct
  modes, `find_records`/`merge_records`, REST limits, filters, pagination) against official docs.
- Removed the author's CRM hosts, member UUIDs, vertical email drafts and desktop report paths; the
  vertical seeding and tagging scripts became the optional, config-driven segment tagging workflow.
- Added fictional sample data (`examples/`) that exercises every plan action.
