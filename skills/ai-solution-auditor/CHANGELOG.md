# Changelog

## 2.0.0 — 2026-12-07

- Orchestration moved from an experimental agent-team setup to the Agent tool: five auditors in one
  parallel message, then ideation, roadmap and report in sequence. The lead orders the phases instead of
  agents polling for each other's files. A general-purpose fallback works when the agents are not installed.
- The eight agent definitions now ship inside the skill, de-branded, with valid colours, model aliases
  and no machine-specific MCP tools. Each returns a short summary instead of messaging a team.
- Infra audit rebuilt around consent and a fixed allowlist. `infra_snapshot.sh` runs 77 read-only,
  non-interactive commands under timeouts (13 only with `--sudo`, 6 more with `--deep`) and redacts secrets,
  emails and IPs on the server. Risky commands (`printenv`, `ps aux` arguments, unfiltered `docker inspect`,
  `pm2 list`, `nginx -T`, prompting database clients) are gone.
- AI audit adds evaluation coverage, a prompt-injection surface map with a consent-gated canary test
  (OWASP LLM Top 10 2026 and Agentic Top 10), and data retention per vendor and endpoint.
- Model guidance replaced: a job-to-tier table with Anthropic, OpenAI and Google models and prices
  verified on 2026-12-07, live-check instructions, and the gotchas that change real cost (tokenizers,
  scheduled price changes, deprecation re-routing).
- New `check_audit.py` quality gates after every phase: required sections, every vision component, every
  Critical finding, traceable IDs, and a secret scan before anything is shared.
- Shared scoring rules: severity definitions, finding IDs, a "not assessed" status that never counts as a
  score, and a fast-track rule so risk fixes are not out-scored by features.
- Regional analysis became an optional module, with Saudi Arabia and the Gulf as one worked example.
- Back office and website audits are explicitly browse-only. The GitHub issues export sits behind a
  confirmation gate and requires a private repository.
- A complete fictional example (Fieldnote) with every phase file and a trimmed final report.
