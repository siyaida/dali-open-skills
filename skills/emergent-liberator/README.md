# Emergent Liberator

> An emergent.sh GitHub export goes in; an independent, tested app with a Docker Compose + Caddy bundle for any VPS comes out.

Apps generated on emergent.sh look portable but lean on the platform: a private LLM wrapper, a
Universal Key, Emergent-hosted sign-in, `/app` paths and a supervisor you never see. This skill
finds every one of those, replaces them with code you own (keeping the interfaces the app already
calls), proves the result installs, tests, boots and answers on every route, and writes the
deployment bundle. The source repo is never touched.

## What you get

| Output | What it is |
|---|---|
| `<repo>-liberated/` on branch `liberation` | the working copy, push disabled until you say otherwise |
| `backend/selfhost/` | drop-in shims: `LlmChat` on the official OpenAI / Anthropic / Gemini SDKs, Stripe checkout on `stripe`, your own Google sign-in, each with offline tests |
| Clean config | `.env.example`, `.env.production.example`, committed env files untracked, a rotation list for leaked keys |
| Test and boot evidence | `.liberator/wave3/test_report.json` and `boot_report.json`: every route called, no paid calls |
| Deployment bundle | Dockerfiles, `docker-compose.yml`, `Caddyfile`, `RUNBOOK.md`, seed script, `DEPLOYMENT_INPUTS.md`, `DEPLOY.md`, a confirmation-gated `scripts/deploy.sh` |
| `LIBERATION_REPORT.md` | what changed and why, model IDs to check, decisions still owed |

## Example

You say: *"Liberate our emergent.sh repo for Fieldnote and get it ready for a VPS at
app.fieldnote.example."*

Claude asks five short questions, creates `fieldnote-liberated`, and runs five scanners in
parallel. They find `LlmChat` calls with `gpt-4o` and a Claude model, Stripe checkout through
an Emergent test key, Emergent Google sign-in, a committed `backend/.env` with a live key, and a
frontend that builds `${REACT_APP_BACKEND_URL}/api`. Wave 2 swaps the imports to
`selfhost.llm_chat` and `selfhost.stripe_checkout`, adds Google OAuth that keeps the same
`users` and `user_sessions` collections, and writes the env examples. Wave 3 installs, fixes
two failing tests, boots the API, and gets a non-500 answer from all 23 routes. You get the
bundle and a note: rotate the OpenAI key, it is still in the original repo's history.

## Requirements

- Claude Code with the Agent tool, on macOS, Linux or Windows (native or WSL).
- git and Python 3.10+. Node (the app's version) and Docker for wave 3 and the local stack test;
  without Docker, tests needing MongoDB use a local `mongod` or are skipped and reported.
- No paid calls during the run. Deploying needs your own provider keys, a VPS and a domain.
- Time: roughly 30 to 90 minutes for a typical export.

## Install

```
/plugin install product-engineering@dali-open-skills
```

Manual: copy `skills/emergent-liberator` to `~/.claude/skills/`.

## How it works

```
0 Pre-flight  questions, liberator.py prepare (sibling copy, push disabled)
1 Recon       5 read-only scanners in parallel  -> validate gate, decisions with you
  Ownership   plan-ownership: every file gets exactly one wave-2 owner
2 Remediate   4 writers in parallel (deps, shims, config, TODOs) -> ownership check, local commit
3 Prove       test runner: install, test, build, boot, call every route, fix up to 3 loops
  Package     4 artifact roles in parallel (docker, docs, seed, deploy)
  Final       residue scan to 0, compose check, local stack run, LIBERATION_REPORT.md
```

Pushing, creating a repo, deploying and any live provider call wait for your explicit yes.
An optional mode runs the same waves as an experimental Claude Code agent team in tmux panes.

## Gotchas it already knows

- `REACT_APP_BACKEND_URL` must be an empty string behind one host; `/api` gives `/api/api`, unset gives `undefined/api`.
- `emergentintegrations` is not on PyPI: remove the package and its extra index URL, then re-pin what it pulled in.
- The real API is `LlmChat` / `UserMessage` and `payments.stripe.checkout`; older notes about `LlmClient` or `StripePlaybook` describe classes that never existed.
- Emergent test Stripe keys and Universal Keys only work through Emergent's proxy.
- Untracking a committed `.env` does not remove it from history; the keys must be rotated.
- Parallel agents that edit the same file or each run `git commit` lose work; one owner per file, one commit per wave.
- `.emergent/cron/` can hold real scheduled jobs; port them before deleting the folder.
- Motor is deprecated and `google-generativeai` is out of support; the replacements are PyMongo Async and `google-genai`.

## Limits

- Built for the FastAPI + React + MongoDB template. Next.js frontends get an adapted image; Expo
  mobile apps get the backend only.
- Shims cover chat, image generation, Stripe checkout and Google sign-in. Video and realtime
  helpers become decisions for you, not guesses.
- Chat history: the shim keeps turns per `LlmChat` instance; apps that expect server-side memory
  across requests need a small change, which the report flags.
- It does not rewrite git history, rotate keys, buy servers or set DNS.
- Emergent changes its templates; the scanners confirm every assumption against the actual repo.

## Origin

Distilled from real liberations of emergent.sh exports and re-checked on 2026-12-07 against the
public `emergentintegrations` source, Emergent's help center and current SDK releases. Examples use
the fictional brand Fieldnote.
