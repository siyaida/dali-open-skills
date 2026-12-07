# PostHog capability matrix

Verified 2026-12-07 against posthog-js 1.457, posthog-node 6.7, posthog (Python) 8.13,
@posthog/ai 8.24 and posthog.com/docs. Product names change; when the PostHog app and this table
disagree, trust the app and note it in the report.

| # | Product | Browser (posthog-js) | Server (Python / Node) | Wire when | Common miss |
|---|---|---|---|---|---|
| 1 | Product analytics | `posthog.capture(event, props)` | `capture(event, distinct_id=..., properties=...)` / `capture({distinctId, event, properties})` | Always | Inconsistent names; use `object verb` (`tender submitted`) |
| 2 | Web analytics | `defaults` date ≥ `'2025-05-24'` gives `capture_pageview: 'history_change'`; `capture_pageleave` | n/a | Always | No `defaults`, so SPA pageviews only on first load (G10) |
| 3 | Session replay | `session_recording: {...}` + project setting | Server events join via tracing headers | Debugging UX | Rendered sensitive text not masked (G21) |
| 4 | Error tracking | `capture_exceptions: true`, `posthog.captureException(e)` | Python `enable_exception_autocapture=True`, `capture_exception(e)`; Node `enableExceptionAutocapture`, `setupExpressErrorHandler` | Always | All opt-in (G11); worker errors (G29) |
| 5 | Feature flags | `isFeatureEnabled`, `getFeatureFlag`, `onFeatureFlags` | `evaluate_flags(...)` snapshot, `feature_enabled(key, id, groups=...)` | Shipping behind a flag | No `groups` server-side (G33) |
| 6 | Experiments | Same as flags + variant switch | Same | A/B tests | Null before launch (G35) |
| 7 | Surveys | Rendered by the SDK from remote config; `capture('show_x_survey')` as trigger | n/a | Feedback | Trigger conditions missing (G38) |
| 8 | Product tours | Rendered by the SDK from remote config | n/a | Onboarding | Shares the surveys/remote-config path; blocked without the proxy |
| 9 | AI observability (LLM analytics) | `@posthog/ai` wrappers (Node/edge) | `posthog.ai.anthropic`, `posthog.ai.openai`, `posthog.ai.langchain`, `posthog.ai.gemini`, `posthog.ai.otel` | Any LLM call | Old import path (G27); full content by default (G41) |
| 10 | Logs | `logs: {serviceName, environment, serviceVersion}`, `posthog.logger.*`, `captureLog()` | Node `logs` option + `client.logger`; Python via OpenTelemetry OTLP | Need logs next to replays | `serviceName` unset gives `unknown_service`; no Python handler (G32) |
| 11 | Group analytics | `posthog.group(type, key, props)` | `group_identify(...)`, `groups=` on capture and flags | Multi-tenant B2B | Paid add-on (G39) |
| 12 | Heatmaps | `enable_heatmaps` or project setting | n/a | Layout work | Needs traffic to be useful |
| 13 | Toolbar | Loaded via `ui_host` | n/a | Dev and QA | Broken when `ui_host` is missing behind a proxy (G01) |
| 14 | Revenue analytics | Revenue events/properties or a payment data source | Same | Monetised product | Set currency explicitly |
| 15 | Data warehouse | n/a (UI sources) | SQL in PostHog | Join product data with billing/CRM | Syncs are async |
| 16 | Workflows / CDP destinations | Trigger events only | Trigger events only | Outbound alerts, webhooks, exports | Built in the UI; events need stable shapes |
| 17 | Cohorts | n/a (UI) | Flag conditions may need remote evaluation | Segmentation | Static cohorts drift |
| 18 | PostHog MCP | n/a | MCP server for agents | Agents reading live project state | Needs OAuth or a scoped `phx_` key |
| 19 | Managed reverse proxy | Changes `api_host` | n/a | No infra to run a proxy | Not HIPAA-compliant per PostHog |

## Default order of work

1. Proxy, region, product analytics, web analytics, error tracking, identity (free-tier friendly).
2. Backend context: tracing headers, request middleware, server exception capture, workers.
3. Feature flags with groups and `evaluate_flags`; experiments after flags are healthy.
4. AI observability when the app calls an LLM.
5. Session replay with a masking plan.
6. Surveys and product tours once identity is reliable.
7. Logs, workflows, CDP, data warehouse when there is a concrete use.

## Things to flag at the gate

- Group analytics is a paid add-on.
- Replay, surveys, logs and AI events are usage-priced with free allowances; quote
  posthog.com/pricing rather than numbers from memory.
- Destinations and high-volume workflows add processing on top of ingestion.
