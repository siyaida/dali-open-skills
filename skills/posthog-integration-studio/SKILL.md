---
name: posthog-integration-studio
description: >-
  Audits a SaaS codebase against the full PostHog product surface, wires the missing pieces
  behind a single approval gate, and writes a project-tailored cookbook and roadmap, using a team
  of parallel subagents that already know 44 gotchas from real integrations. Includes an LLM analytics mode
  for Python backends that call the Anthropic or OpenAI SDKs (wrapped clients, ASGI middleware,
  Celery boundary, JWT identity stitching). Use when the user says "wire up PostHog for this
  project", "scan this SaaS against PostHog", "audit our PostHog coverage", "add LLM analytics
  or AI observability with PostHog", "write a PostHog cookbook or roadmap", or "run the PostHog
  Integration Studio".
license: MIT
compatibility: >-
  Claude Code with the Agent tool, on Windows, macOS or Linux. Python 3.10+ for the helper
  scripts (stdlib only). A PostHog Cloud project token (phc_) to wire code; optional secret key
  (phx_ or phs_) for server-side local flag evaluation and the PostHog MCP server. tmux only for
  the optional visible mode.
metadata:
  version: "2.0.0"
  last-verified: "2026-12-07"
---

# PostHog Integration Studio

Scan a codebase, compare it with everything PostHog can do, wire what is missing after one
approval, verify it, and leave behind a cookbook and a roadmap written for this project.
The orchestrator is you. The work is done by subagents defined in `${CLAUDE_SKILL_DIR}/agents/`.

## Phase 0 — Inputs and fingerprint (you, no subagents)

Ask once for whatever the request did not already give:

1. **Codebase path** (default: current directory) and **scope**: `audit` (reports only) or `wire`
   (reports plus code changes).
2. **Region**: `us` or `eu`. It must match the project the token was issued in.
3. **Hosting**: `direct`, `proxy` (own nginx/Caddy/Next.js/Vercel rewrite), `cloudflare` (proxy behind
   Cloudflare), or `managed-proxy` (PostHog's managed reverse proxy).
4. **Tenant model**: `single` or `multi`; if multi, the group key (default `company`).
5. **Output folder** for the cookbook, roadmap and audit. Always ask; suggest `<repo>/docs/posthog/`.
6. **Run folder** for agent outputs. Suggest `<output>/.posthog-run/` and add it to `.gitignore`.

Never ask the user to paste a secret into chat. Tell them which env var names to set
(`POSTHOG_PROJECT_TOKEN`, `POSTHOG_HOST`, optional `POSTHOG_SECRET_KEY`) or reuse the names the repo
already has.

Then run, in order:

```bash
python "${CLAUDE_SKILL_DIR}/scripts/studio.py" init --run-dir RUN --codebase REPO \
  --region eu --hosting proxy --tenant multi --group-key company --scope wire --output OUT
python "${CLAUDE_SKILL_DIR}/scripts/studio.py" check --run-dir RUN
python "${CLAUDE_SKILL_DIR}/scripts/studio.py" detect --run-dir RUN
```

- `check` compares region, host and key prefixes from the environment (it prints prefixes and
  lengths only). A region/host mismatch is a hard stop: explain it and wait for the user.
- `detect` writes `RUN/detect.json`: stack, PostHog SDK versions, LLM SDKs, workers, proxy files,
  legacy patterns (`posthog.openai`, `Posthog(api_key=`, `__add_tracing_headers`, origin-based
  tracing hosts), and whether the repo vendors PostHog's own agent skill
  (`node_modules/posthog-js/skills/posthog-js/`). If it does, every agent treats that skill's
  `references/config.md` as the source of truth for browser init options.

**LLM analytics mode** turns on when `detect.json` reports `llm_mode: true` (a Python backend that
imports `anthropic` or `openai`, or a CLI subprocess call) or when the user asks. It adds the LLM
call-site inventory, wrapped clients, privacy decision, worker boundary and identity stitching
described in `references/llm-analytics.md` and `references/python-backend.md`.

## The team

| Phase | Agent (file in `agents/`) | Model | Writes | Runs |
|---|---|---|---|---|
| 1a | `posthog-scanner` | sonnet | `RUN/outputs/1a-scanner.md` | parallel |
| 1b | `posthog-mapper` | sonnet | `RUN/outputs/1b-mapper.md` | parallel |
| 1c | `posthog-gap-analyst` | sonnet | `RUN/outputs/1c-gaps.md` | parallel |
| 2 | `posthog-architect` | opus | `RUN/outputs/2-plan.md` | after 1a-1c |
| gate | you | — | — | user approval |
| 4 | `posthog-implementer` | opus | code changes + `RUN/outputs/4-build.md` | after approval |
| 5 | `posthog-qa` | sonnet | `RUN/outputs/5-qa.md` | after 4 |
| 6a | `posthog-cookbook-writer` | sonnet | `OUT/cookbook.md` | parallel |
| 6b | `posthog-roadmap-writer` | sonnet | `OUT/roadmap.md`, `OUT/audit.md` | parallel |

With `scope: audit`, skip phases 4 and 5; the cookbook then describes the plan, not shipped code.

### How to spawn an agent

For each agent: if a subagent with that name is installed, call the **Agent** tool with
`subagent_type` set to it. Otherwise call the Agent tool with `subagent_type: "general-purpose"` and
put the body of `${CLAUDE_SKILL_DIR}/agents/<name>.md` (everything after the frontmatter) at the top
of the prompt. In both cases, append this run brief with absolute paths filled in:

```text
RUN BRIEF
skill_dir:   <absolute path of this skill>
codebase:    <absolute repo path>
run_dir:     <absolute RUN path>
output_dir:  <absolute OUT path>
config:      <run_dir>/config.json
detect:      <run_dir>/detect.json
llm_mode:    true|false
your_output: <exact file this agent must write>
Read <skill_dir>/references/gotchas.md before anything else.
End your output file with the line: <!-- studio:done -->
```

Agents in the same phase go out in **one message with several Agent calls** so they run in
parallel. Wait for all of them, then run `python "${CLAUDE_SKILL_DIR}/scripts/studio.py" status
--run-dir RUN`; it lists any output that is missing or lacks the `<!-- studio:done -->` line.
Re-run only the agent that failed, once. If it fails again, tell the user and continue with what
you have.

## Phase 1 — Scan (3 agents in parallel, read-only)

Spawn `posthog-scanner`, `posthog-mapper` and `posthog-gap-analyst` together. Each reads the repo
and `detect.json` on its own; none depends on another's output.

## Phase 2 — Plan

Spawn `posthog-architect`. It reads the three Phase 1 outputs and writes `2-plan.md`: every file to
create or change, exact init options, middleware, proxy block, env var names, CORS change, privacy
decisions, cost-relevant add-ons, and the verification subset for QA.

## The approval gate (the only one)

Read `2-plan.md` and show the user one block like this, then ask **Approve / Modify / Cancel**:

```text
PostHog plan for Fieldnote (from 2-plan.md)
Stack     FastAPI + Celery / Vite + React / nginx behind Cloudflare (Full)
Region    EU          Tenant model  multi (group "company")      LLM mode  on
Will wire
  proxy     nginx /ingest -> eu.i.posthog.com, /ingest/static -> eu-assets (SNI on)
  browser   posthog-js ^1.457, defaults '2026-08-30', capture_exceptions, tracing_headers
            [app.fieldnote.example], replay with maskTextSelector on tender text
  identity  identify(String(user.id)) + group('company', ...) on every mount; reset on logout
  backend   posthog>=8: PosthogASGIMiddleware, identify_context from JWT user_id claim
  workers   PosthogCeleryIntegration in web + worker processes
  LLM       posthog.ai.anthropic + posthog.ai.openai wrappers, privacy_mode on (metadata only)
  flags     is_enabled helper with groups=, evaluate_flags snapshot on captures
Needs your decision
  - Group analytics is a paid add-on (G39)
  - Console log recording stays off unless you say so (G20)
Files: 6 new, 11 changed. QA checks: 24. Nothing is committed.
```

On **Modify**, send the user's changes to the architect (re-spawn with the feedback appended) and
show the gate again. On **Cancel**, skip to Phase 6 with `scope: audit`.

## Phase 4 — Implement

Spawn `posthog-implementer` with the approved plan. It edits the working tree only: no commits, no
real `.env` files, no secrets inlined, no PostHog resources created.

## Phase 5 — Verify

Spawn `posthog-qa`. It walks `references/verification-checklist.md` against the changed code and
runs `scripts/posthog_smoke.py bundle` on a build output if one exists. If QA reports FAIL items,
re-spawn the implementer with `5-qa.md` as input, then QA again. Stop after two loops and report
what is still failing.

Live checks (smoke event to PostHog, proxy GET on a deployed host) touch real systems. Offer them as
commands the user runs, or run them only after the user says yes:

```bash
python "${CLAUDE_SKILL_DIR}/scripts/posthog_smoke.py" proxy https://app.fieldnote.example --prefix /ingest
python "${CLAUDE_SKILL_DIR}/scripts/posthog_smoke.py" event https://app.fieldnote.example --prefix /ingest --send
```

## Phase 6 — Cookbook and roadmap (2 agents in parallel)

Spawn `posthog-cookbook-writer` and `posthog-roadmap-writer` together. The cookbook fills
`references/cookbook-template.md` with this project's real paths, env names, events and the gotchas
that applied. The roadmap phases every product not wired this run, with triggers, effort, PostHog UI
steps and a code skeleton for this stack, and writes the capability snapshot to `audit.md`.

## Final report to the user

List files written and changed, QA result, decisions still open, and the next commands to run
(build, deploy, live smoke). Mention that `RUN/` holds every agent's output for review.

## Rules for every phase

- The source of truth for options is the installed SDK, then PostHog docs, then this skill. If they
  disagree, follow the SDK and note it in the report.
- Secrets: read env var **names**, never print values. Only `phc_` tokens may reach browser code.
- Creating PostHog resources (flags, surveys, dashboards) through the MCP server or API, sending live
  events, deploying, committing or pushing all need an explicit yes from the user.
- PostHog MCP (optional, for the roadmap writer and QA to read live project state):
  `references/posthog-mcp.md`.

## Optional: watch the agents in tmux

Default mode runs everything through the Agent tool and works on every OS. To watch each agent in
its own tmux window (macOS, Linux or WSL), follow `references/tmux-mode.md`. That mode starts
normal interactive `claude` sessions, so you approve their tool use as usual; it never uses
`--dangerously-skip-permissions`.

## When things go wrong

- **No credentials yet**: run `scope: audit`. Plans and docs use placeholder env names.
- **Stack not covered by `stack-recipes.md`**: the architect works from first principles and says so
  in the plan; the gate summary repeats it.
- **Agent output missing**: re-run that agent once (see How to spawn), then continue and report.
- **Region mismatch**: stop before Phase 1 (G08).

## References (read when)

- `references/gotchas.md` — always; every agent reads it first.
- `references/capability-matrix.md` — mapping coverage, planning, roadmap.
- `references/verification-checklist.md` — QA phase; also the source of the gate's check count.
- `references/stack-recipes.md` — choosing where init, identity and middleware go per framework.
- `references/proxy-configs.md` — any hosting other than `direct`.
- `references/identity-and-headers.md` — identify, group, reset, tracing headers, CORS, JWT claims.
- `references/python-backend.md` — Python SDK setup, ASGI/Django middleware, Celery, migration from 3.x.
- `references/llm-analytics.md` — LLM analytics mode (Anthropic/OpenAI Python, JS, privacy, CLI fallback).
- `references/flags-and-experiments.md` — flags, experiments, `evaluate_flags`, local evaluation.
- `references/session-replay-privacy.md` — masking decisions for sensitive surfaces.
- `references/surveys-logs-workflows.md` — surveys, product tours, logs, workflows and CDP.
- `references/posthog-mcp.md` — connecting the PostHog MCP server.
- `references/cookbook-template.md` — the cookbook writer's skeleton.
- `references/tmux-mode.md` — the optional visible mode.
- `examples/` — drop-in snippets for browser, proxy, Python and Node, all for the Fieldnote example app.
