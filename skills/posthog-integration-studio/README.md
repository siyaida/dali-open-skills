# PostHog Integration Studio

> A SaaS codebase goes in; PostHog wired end to end after one approval, plus a cookbook and roadmap written for that codebase, comes out.

Most PostHog setups work in the demo and quietly lose data in production: blocked by ad blockers,
split across two people, sent to the wrong region, or missing every server-side error. This skill
scans the code against the whole PostHog product surface with a team of parallel subagents, plans
the wiring, waits for your yes, implements it and checks it against 44 gotchas found in real
integrations and in the SDK source. An LLM analytics mode covers Python backends that call the
Anthropic or OpenAI SDKs.

## What you get

| Output | What it is |
|---|---|
| `audit.md` | Capability snapshot: 19 PostHog products marked wired, partial, missing or not relevant, with evidence |
| `2-plan.md` + one approval gate | Every file to create or change, init options, proxy block, env names, CORS, privacy and cost decisions |
| Code changes (optional) | Browser init, identity and groups, reverse proxy, backend middleware, worker boundary, wrapped LLM clients, flag helper; working tree only, nothing committed |
| `5-qa.md` | Up to 34 checks against the changed code, with a bundle scan for leaked secret keys |
| `cookbook.md` | Where everything lives, env vars, events, flags, errors, AI observability, the gotchas that applied |
| `roadmap.md` | Every product not wired yet, phased, with triggers, effort, UI steps and a code skeleton for this stack |

## Example

You say: *"Wire up PostHog for this project. EU cloud, nginx behind Cloudflare, multi-tenant by company."*

Claude runs the fingerprint and finds Fieldnote's stack: Vite + React, FastAPI, Celery, and two
modules that call the Anthropic and OpenAI SDKs, so LLM analytics mode turns on. Three scanners
run in parallel, the architect writes a plan, and you see one summary: `/ingest` proxy with SNI,
`tracing_headers` set to `app.fieldnote.example` (a hostname, not an origin), identity from the
JWT `user_id` claim instead of the editable username, wrapped clients with privacy mode on, and a
note that group analytics is a paid add-on. You approve; it implements, QA passes on the second
loop, and the cookbook lands in `docs/posthog/`.

## Requirements

- Claude Code with the Agent tool (Windows, macOS or Linux). Python 3.10+ for the helper scripts;
  stdlib only.
- A PostHog Cloud project token (`phc_`) to wire code. Optional: a secret key (`phs_` or `phx_`)
  for server-side local flag evaluation, and the PostHog MCP server for live project reads.
- No paid calls of its own. Time: 20-60 minutes for audit only, 1-3 hours with wiring and QA.
- Optional: tmux, to watch each agent in its own window.

## Install

```
/plugin install product-engineering@dali-open-skills
```

Manual: copy `skills/posthog-integration-studio` to `~/.claude/skills/`.

## How it works

```
0 Fingerprint  studio.py init / check (region, keys) / detect (stack, SDKs, LLM mode, legacy code)
1 Scan         scanner + mapper + gap analyst, in parallel, read-only
2 Plan         architect writes 2-plan.md
  Gate         one summary: Approve / Modify / Cancel
4 Implement    working tree only; no commits, no secrets, no PostHog resources created
5 Verify       QA against the checklist; at most two fix loops
6 Write        cookbook writer + roadmap writer, in parallel
```

Live checks (a test event, a proxy request on a deployed host), commits, deploys and creating
flags or surveys through the MCP server all wait for an explicit yes.

## Gotchas it already knows

- `tracing_headers` matches hostnames; `[window.location.origin]` never matches, so server events never join the session.
- An nginx proxy to `*.i.posthog.com` without `proxy_ssl_server_name on` fails the TLS handshake.
- `/static/*` and `/array/*` must go to the `-assets` host, everything else to the ingestion host.
- The Python SDK defaults to the US region when no host is set; an EU token then sends nowhere.
- `posthog-python` 8.x: `Posthog(api_key=...)` raises, `identify()` is gone, AI wrappers moved to `posthog.ai.*`.
- A broad `except Exception` around the wrapper import hid a wrong path for weeks; catch `ImportError` only.
- JWTs whose `sub` is a username split one person in two the day they rename themselves.
- Server-side flag checks ignore group targeting unless every call passes `groups=`.

## Limits

- PostHog Cloud (US or EU) is the target; self-hosted PostHog works but is not what it checks against.
- It plans pricing-relevant add-ons (group analytics, replay volume) but does not estimate your bill.
- Stacks outside `references/stack-recipes.md` get a first-principles plan, flagged as such.
- It does not create dashboards, flags or surveys unless you approve each one.
- Unverified detail: experiments may return `None` before launch on some SDKs; the code treats it as control.

## Origin

Distilled from real PostHog rollouts on multi-tenant SaaS products, merged with an LLM
telemetry pass for a Python AI backend, and re-checked against the current SDK source. Examples
use the fictional brand Fieldnote.
