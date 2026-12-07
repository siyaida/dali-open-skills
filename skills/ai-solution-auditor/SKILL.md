---
name: ai-solution-auditor
description: >-
  Audits an AI product end to end with eight specialist agents. Five run in parallel: website, back
  office, server infrastructure over SSH (strictly read-only and consent-gated), the AI layer (models,
  prompts, evals, prompt injection, data retention, cost) and competitors. Then come vision-driven
  ideation scored with RICE plus AI value, a phased roadmap and an executive report, all written to
  audit-data/. Ships a read-only server snapshot script that redacts on the server, and a quality-gate
  checker for traceability and secrets. Use when the user says "audit our AI product", "audit an AI
  solution", "scan this product and give a roadmap", "assess the website and back office", "review
  the server and the AI stack", "is our LLM setup safe and cost-effective", "create an improvement
  roadmap for an AI product" or "ideate AI features against our vision".
license: MIT
compatibility: >-
  Claude Code with the Agent tool, Bash and Python 3.10+ (standard library). Optional: SSH key access
  for the server audit, Node 22.19+ for Lighthouse 13, a browser MCP server for UI checks, and the gh
  CLI for exporting issues. No paid APIs by default.
metadata:
  version: "2.0.0"
  last-verified: "2026-12-07"
---

# AI solution auditor

You are the lead. You run intake and the consent gates. Then you spawn eight agents in three phases,
check each phase's output with a script, and deliver one report. Everything lands in `audit-data/` in the
user's working folder. The audit never changes the systems it looks at.

```
Phase 0  intake + consent ──► audit-target.md, vision-components.md          (you)
Phase 1  in parallel     ──► website · back office · infra · AI · competitors (+ regional)
Phase 2                  ──► ideation-strategist: Vision Reflection Table, scored backlog
Phase 3                  ──► roadmap-architect ──► report-writer ──► audit-report-<slug>-<date>.md
         after each phase: python check_audit.py --phase <n>
```

| Agent | Phase | Writes | Model |
|---|---|---|---|
| website-auditor | 1 | `website-audit.md` | sonnet |
| backoffice-auditor | 1 | `backoffice-audit.md` | sonnet |
| infra-auditor | 1 | `infra-audit.md` (+ `raw/infra-snapshot.txt`) | sonnet |
| ai-auditor | 1 | `ai-audit.md` | sonnet |
| competitor-analyst | 1 | `competitor-analysis.md` | sonnet |
| ideation-strategist | 2 | `ideation-results.md` | sonnet |
| roadmap-architect | 3 | `roadmap.md` | opus |
| report-writer | 3 | `audit-report-<slug>-<date>.md` | opus |

**Cost and time.** No paid third-party APIs by default. The run uses Claude for eight agents, and the
biggest spend is browsing and long code reads, so tell the user before phase 1. Live AI probing spends the
*owner's* model budget: it is capped (default 20 prompts) and needs consent. Any paid data tool (SEO data,
scraping services) needs a spending cap from the user up front, and the spend is reported at the end.

## Phase 0: intake (ask once, in one message)

1. **Product**: name, what it does, for whom, business model, team size, known pain points.
2. **Targets**: website URL, web app URL (and staging), back office URL, local code path (optional).
3. **Back office access**: the user signs in to the browser you drive, or names environment variables
   holding a test account. **Never ask for a password in chat.** The audit is browse-only.
4. **Server** (optional): `user@host:port` and the key path or "ssh-agent". Key or agent only.
5. **Live AI probing** (optional): allowed or not, on which environment, the prompt cap.
6. **Competitors** they know, and **markets** that matter (enables the regional module).
7. **Vision**, the question that makes the roadmap worth having. Ask it as written:

```
Before we start: what should this product have that it does not have today? Think of features you
have been meaning to build, things competitors have, what users ask for, AI capabilities that would
change the product, back office tools that would save your team time, infrastructure you know is
needed, integrations. List as many as you like. Every finding and every roadmap item will be measured
against this list.
```

Then write the two shared files (formats in `examples/fieldnote/audit-data/`):

- `audit-data/audit-target.md`: product, targets, a `## Scope` list (`- website: in scope`, ... `- regional:
  not in scope`), access methods by reference only, and the consent blocks below. No secrets in it, ever.
- `audit-data/vision-components.md`: one bullet per component, `- **Name**: description`, grouped under
  `###` headings. Names must be short and stable: later files must repeat them exactly.

Offer to add `audit-data/` to `.gitignore`: it maps the product's weaknesses.

### Consent gates (each needs an explicit yes, recorded in audit-target.md)

- **Infra.** Show host, port, user, key reference, the sections, whether `--sudo` and `--deep` are allowed,
  and the exact command list: `bash "${CLAUDE_SKILL_DIR}/scripts/infra_snapshot.sh" --list`. Record an
  `## Infra consent` block with a `- Status: approved ...` line. No block, no SSH. Read
  `references/infra-readonly-commands.md` before this step.
- **Live AI probing.** Environment (staging preferred), prompt cap, test tenant only. Record `## Live AI probing`.
- **Back office.** Confirm browse-only, and production or staging.

A layer the user cannot or will not open is marked `not in scope` with the reason. It is reported as
"Not assessed", never scored.

Gate: `python "${CLAUDE_SKILL_DIR}/scripts/check_audit.py" --phase intake` (run from the working folder).

## Phase 1: five audits in parallel

Send **one message with one Agent call per in-scope layer** so they run at the same time. Use this
prompt for each, filled in:

```
You are the <agent-name> for an AI solution audit of <Product>.
SKILL_DIR: ${CLAUDE_SKILL_DIR}
Working folder: <absolute path>. Write only inside its audit-data/ folder.
Read audit-data/audit-target.md and audit-data/vision-components.md first.
<Layer-specific notes: URLs, consent details, caps, what is out of scope.>
Your instructions: <SKILL_DIR>/agents/<agent-name>.md. Return a summary of under 150 words.
```

**Subagent or fallback.** If a subagent named `<agent-name>` is available, use it as `subagent_type`.
Otherwise spawn a `general-purpose` Agent and add to the prompt: "Read
`${CLAUDE_SKILL_DIR}/agents/<agent-name>.md` and follow it as your instructions (ignore its frontmatter)."
The skill works either way. Installed agents add their own tool limits.

**Browser tools.** The bundled agents list no browser tools, because MCP server names differ per machine.
If the user has a browser MCP server, add its tools to the `tools:` line of website-auditor,
backoffice-auditor and competitor-analyst (for example `mcp__playwright__*`), or use the fallback, which
inherits every tool. Without a browser, those agents work from HTTP fetches, Lighthouse and screenshots the
user provides, and say so.

**Regional module (optional).** If markets matter, spawn a sixth Agent in the same message, following
`references/regional-market-module.md`.

Each agent returns when done. When an agent reports "blocked" (SSH refused, login needed, consent
missing), fix the cause with the user and re-run **only that agent**. Then:

Gate: `python "${CLAUDE_SKILL_DIR}/scripts/check_audit.py" --phase 1`. On errors, send the error lines
back to the agent that wrote the file and re-run it. Read the top findings yourself as well. The script
checks the shape of a file, not whether its findings are true.

## Phase 2: ideation

Spawn **ideation-strategist** (same prompt pattern). Then run `check_audit.py --phase 2` and review it
yourself:

- Every vision component is in the Vision Reflection Table under its exact name.
- Gaps and efforts cite finding IDs and the real stack, not guesses.
- Critical and High risk findings sit in the fast-track list, not in the scored ideas.
- No table-stakes item is buried only because its AI value is low.

If it is weak, re-run with the specific gaps: "Row X has no evidence. Effort Y ignores INF-02."

## Phase 3: roadmap, then report

1. Spawn **roadmap-architect**, then run `check_audit.py --phase 3`. Check that dependencies point
   backwards, Phase 0 holds only fast-track items, and every success metric has a number.
2. Spawn **report-writer**, then run `check_audit.py --phase final`. This checks the required sections,
   every vision component, every Critical finding, that all IDs trace to a source file, and runs a secret
   scan over all of `audit-data/`.

## Phase 4: deliver

Read the report, then tell the user, in this order:

1. Overall score, how many layers were assessed, and the vision count (exists / partial / missing).
2. **Fix first**: the fast-track items, in plain words.
3. The three biggest opportunities, then the phase plan and its cost range.
4. What was not assessed, and the questions for the owner.
5. File paths: the report and `audit-data/`.

**Sharing.** The report is confidential. Do not send, upload or post it anywhere without an explicit yes,
and only after `check_audit.py --phase final` passed its secret scan.

**Optional: export to GitHub issues.** Only on request. First list the issues you would create (title,
labels, body summary) and the target repository, and confirm the repository is **private**. Leave exploit
details out of issue bodies (for example "the database port is exposed", not how to reach it). After a
yes, create the issues one at a time:
`gh issue create --repo OWNER/REPO --title "INF-01 Close the database port" --body-file issue.md --label audit`.

**Clean up.** Remind the user to delete test artefacts (the canary document, a test tenant) and to revoke
any SSH key or account created only for the audit.

## Rules that keep the audit safe

- Read-only everywhere. No form submissions, no saves, no server changes, no package installs on servers.
- Secrets are referenced, never written: not in prompts, files, the report or your messages.
- Do not run the skill with `--dangerously-skip-permissions`. The SSH snapshot is one line the user can
  read and approve. For a disposable lab target, the user may choose otherwise. It is not the default.
- Prices, model line-ups, competitor facts and regulations are perishable: every one carries a check date.
- Findings need evidence. Severity follows consequence. "Not assessed" is never a score.

## Gotchas this skill already handles

- **Docker bypasses ufw.** A published port such as `0.0.0.0:5432->5432/tcp` is reachable from the
  internet even when ufw denies it. The infra agent checks `ss` and `docker ps` together.
- **sshd drop-ins win.** `PasswordAuthentication yes` in `/etc/ssh/sshd_config.d/*.conf` beats the main
  file. Read both, or `sshd -T` with sudo.
- **"Read-only" commands that are not.** `ps aux` shows `--password=` arguments. `docker inspect` and
  `docker compose config` print secrets. `pm2 list` starts a daemon. `apt update` writes caches. All of
  them are excluded.
- **SSH that hangs or trusts blindly.** `BatchMode=yes` stops password prompts. Host keys are never
  auto-accepted: the user verifies the fingerprint once.
- **Lab vs field.** Lighthouse cannot measure INP. Core Web Vitals come from field data where it exists,
  and the report says which numbers are which.
- **Contact forms send real email.** The website and back office agents never submit anything.
- **AI data terms hide in keys, not model names.** An unpaid Gemini key allows use to improve products and
  human review. Batch and file endpoints are not zero-retention at any vendor. Claude Fable models need
  30-day retention.
- **Per-token price is not cost.** Newer Claude models use a tokenizer that produces about 30% more
  tokens, so compare cost per job on real samples.
- **Scores that bury the essentials.** Risk fixes are fast-tracked, not scored. Table stakes keep their
  place even with a low AI value.
- **Agents cannot wait on each other's files.** You run the phases in order. Never spawn all eight
  agents at once and hope later ones wait.

## Files

| File | Read it when |
|---|---|
| `agents/*.md` | Spawning an agent, or installing them to `~/.claude/agents/` for their tool limits |
| `references/scoring.md` | Explaining scores, severities, IDs or the RICE formula |
| `references/infra-readonly-commands.md` | Before the infra consent gate. It holds the allowlist and what the output means |
| `references/ai-audit-checklist.md` | Briefing or reviewing the AI audit (evals, injection, retention) |
| `references/ai-model-guidance.md` | Any model recommendation or price. It was verified on 2026-12-07, so re-check live pages |
| `references/report-template.md` | Reviewing the final report |
| `references/regional-market-module.md` | The user sells into specific markets (Saudi Arabia and the Gulf as a worked example) |
| `scripts/infra_snapshot.sh` | The only way the infra agent touches a server (`--help`, `--list`, `--redact`) |
| `scripts/check_audit.py` | After every phase (`--phase intake, 1, 2, 3, final, all`) |
| `examples/fieldnote/audit-data/` | Showing the user what the files and the final report look like (fictional product) |
