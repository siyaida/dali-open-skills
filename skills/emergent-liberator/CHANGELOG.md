# Changelog

## 2.0.0 — 2026-12-07

- Default orchestration is now plain Agent subagents in three waves, on any OS. Agent teams with tmux or iTerm2 panes are an optional, clearly experimental mode; the WSL requirement is gone.
- Eleven agent definitions in `agents/` with frontmatter and a general-purpose fallback, replacing the inline teammate prompts.
- Rewrote the replacement registry against the real `emergentintegrations` API (`LlmChat`, `UserMessage`, image generation, `payments.stripe.checkout`) and Emergent-managed Google sign-in; removed the invented `LlmClient`, `EmergentAuth` and `StripePlaybook` shims.
- Added shim templates in `examples/selfhost/` on current SDKs (openai, anthropic, google-genai, stripe 17 `v1` services, Authlib) with an offline test.
- Updated pins and platform guidance: Motor to PyMongo Async, `google-generativeai` to `google-genai`, PyJWT and pwdlib notes, Python 3.13, Node 24, MongoDB 8.0, Caddy 2.11, nginx 1.30, Ubuntu 26.04/24.04.
- Added `scripts/liberator.py`: `prepare` (sibling copy with push disabled), `plan-ownership`, `validate`, `ownership`, `residue`, `status`.
- Agents no longer commit in parallel; the orchestrator commits once per wave after an ownership check.
- Added explicit confirmation gates for pushing, deploying and live provider calls; `deploy.sh` has `--dry-run` and a typed confirmation, and test runs use fake keys only.
- Fixed the frontend URL rule (`REACT_APP_BACKEND_URL` empty, not `/api`) and added 23 gotchas covering committed credentials, `.emergent/cron`, cookies and ports.
