# Changelog

## 2.0.0 — 2026-12-07

- Orchestration moved to the Agent tool: eight subagent definitions in `agents/`, parallel phases, one approval gate. The tmux mode is optional and never skips permissions.
- Phase 0 bootstrap is now a deterministic script (`studio.py init/check/detect/status/wait`) instead of an LLM agent.
- Merged the LLM telemetry skill as LLM analytics mode: `posthog.ai.anthropic` / `posthog.ai.openai` wrappers, privacy decision, ASGI middleware, Celery integration, JWT identity stitching, CLI fallback.
- Updated to posthog-python 8.x (`identify_context`, `evaluate_flags`, `secret_key`, framework integrations), posthog-js 1.457 (`defaults: '2026-08-30'`, `tracing_headers`), posthog-node 6.7 and @posthog/ai 8.24.
- Fixed the tracing-header recipe: hostnames, not `window.location.origin`.
- Proxy configs now route `/static` and `/array` to the assets host, drop the obsolete `/decide` rule and cover PostHog's managed reverse proxy.
- Replaced an invented Python log exporter with the OpenTelemetry OTLP path PostHog documents.
- Added `posthog_smoke.py` (bundle secret scan, proxy check, dry-run-by-default test event) and the PostHog MCP install guide.
- Removed all client project names, hosts, keys and people; examples use the fictional Fieldnote app.
