# AI Solution Auditor

> An AI product and the owner's vision go in. Out come a scored, evidence-backed audit of every layer, a phased roadmap and an executive report.

Most audits list problems and stop there. This one asks the owner first what the product should become.
Eight specialist agents then measure the website, back office, server, AI layer and competitors against that
vision, and turn the findings into a roadmap. It is built to be safe on production: the agents are
browse-only, the server snapshot is a fixed list of read-only commands that redacts on the server, and
every consent is recorded.

## What you get

| Output | What it is |
|---|---|
| `audit-data/audit-report-<product>-<date>.md` | Executive report: scorecard, vision gap analysis, findings, backlog, roadmap, risks, recommendations |
| `audit-data/website-audit.md` | Core Web Vitals (field and lab), UX, WCAG 2.2 AA, SEO basics, right-to-left and i18n, front-end code |
| `audit-data/backoffice-audit.md` | Feature inventory, roles, audit trail, data handling, reporting, gap analysis |
| `audit-data/infra-audit.md` | Health, exposed ports, SSH and firewall posture, updates, containers, backups, monitoring, GPUs |
| `audit-data/ai-audit.md` | Model inventory, prompts, eval coverage, prompt-injection surface (OWASP 2026), data retention per vendor, cost, model recommendations |
| `audit-data/competitor-analysis.md` | Dated feature-gap matrix, pricing, positioning, vision coverage |
| `audit-data/ideation-results.md` | Vision Reflection Table, fast-track list, ideas scored with RICE plus AI value plus vision |
| `audit-data/roadmap.md` | Phases 0 to 4, Vision Achievement Tracker, resources and cost, risk register, metrics |

## Example

> "Audit Fieldnote: app.fieldnote.example, the admin at /admin, the server is in my SSH agent, and here is what we want it to do next year."

Claude asks its intake questions once and shows you the exact server commands. It records your consent,
then runs five audits in parallel, ideation, the roadmap and the report, and checks each phase with a
script. You get "Overall 5.1/10. Fix first: the database is reachable from the internet (INF-01), and
tender text goes to an unpaid AI key (AI-03). Seven vision components are planned over six months." See
[the trimmed example report](examples/fieldnote/audit-data/audit-report-fieldnote-2026-12-07.md) and the files next to it.

## Requirements

- Claude Code with the Agent tool; Bash; Python 3.10+ (standard library only).
- Optional: SSH key or agent access to the server; Node 22.19+ for Lighthouse 13; a browser MCP server for
  UI checks; the `gh` CLI for exporting issues.
- No paid APIs by default. The run uses Claude for eight agents. Live AI probing uses the product's own
  model budget, capped at 20 prompts by default and only with consent.
- Time: phase 1 runs in parallel. The total depends on scope and on how quickly you answer the agents'
  questions.

## Install

- Plugin: `/plugin install product-engineering@dali-open-skills`
- Manual: copy `skills/ai-solution-auditor` to `~/.claude/skills/`
- Optional: copy `skills/ai-solution-auditor/agents/*.md` to `~/.claude/agents/` so each agent runs with
  its own tool limits. Without them, the skill uses general-purpose agents with the same instructions.

## How it works

```
Phase 0  intake, vision question, consent gates  ──► audit-target.md, vision-components.md
Phase 1  website · back office · infra · AI · competitors (+ optional regional), in parallel
Phase 2  ideation: Vision Reflection Table, fast-track risks, RICE + AI + vision scoring
Phase 3  roadmap ──► report
         check_audit.py after every phase: shape, vision coverage, ID traceability, secret scan
```

## Gotchas it already knows

- Docker-published ports bypass ufw, so a "firewalled" database can still be on the internet.
- `PasswordAuthentication yes` in an `sshd_config.d` drop-in beats the main file.
- `ps aux`, `docker inspect` and `docker compose config` leak secrets, and `pm2 list` starts a daemon. The snapshot avoids all four.
- Lighthouse cannot measure INP. Field and lab numbers are labelled.
- An unpaid Gemini key lets tender text be used to improve products. Batch endpoints are not zero-retention.
- Newer Claude models produce about 30% more tokens, so cheaper per token is not the same as cheaper per job.
- Critical risks are fast-tracked, not scored, so a shiny AI feature never outranks a security fix.
- Subagents cannot wait on each other. The lead runs the phases in order.

## Limits

- It reads; it does not fix. Remediation is the roadmap's job.
- No penetration testing, load testing or port scanning from outside. Infra findings come from inside the host.
- Cloud consoles (security groups, IAM, managed databases) are out of scope unless the user shares exports.
- Costs are estimates unless the owner shares usage exports. Prices were verified on 2026-12-07 and change often.
- The regional module flags what to check; it is not legal advice.

## Origin

Distilled from audits of production AI products: SaaS platforms, admin panels and single-VPS stacks.
Examples use the fictional tender-response product Fieldnote.
