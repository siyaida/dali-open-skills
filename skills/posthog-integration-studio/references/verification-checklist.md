# Verification checklist

The QA agent marks each applicable item PASS, FAIL or WAIVED (with a reason). Items marked
*(live)* need a running app or a deployed host; QA lists them for the user instead of running them.

## Proxy and network
- **V01** `api_host` points at your own path or domain (or the managed proxy), not `*.posthog.com`. (G01)
- **V02** `ui_host` is `https://us.posthog.com` or `https://eu.posthog.com`. (G01)
- **V03** Region is the same in browser config, backend `host=`, and the token's project. (G08)
- **V04** nginx blocks have `proxy_ssl_server_name on` and `proxy_set_header Host <upstream>`. (G02)
- **V05** `<prefix>/static/` and `<prefix>/array/` go to the assets host, before the catch-all. (G03)
- **V06** *(live)* `posthog_smoke.py proxy <base>` returns 200 with a JavaScript content type.
- **V07** Cloudflare SSL mode matches the origin (dashboard; usually WAIVED with a note). (G05)

## Browser SDK
- **V08** `defaults` is a current date (`'2026-08-30'` or newer), not missing and not `'latest'` in production. (G10)
- **V09** `capture_exceptions: true`. (G11)
- **V10** Token comes from the framework's public env prefix; build contains `phc_`, and no `phx_`/`phs_` (`posthog_smoke.py bundle`). (G12, G13)
- **V11** `init` runs once, before the app renders (not inside a component effect that can run twice without a guard).
- **V12** `identify(<immutable id>)` and `group()` run in the app shell whenever the user resolves; no placeholder IDs. (G14, G15, G16)
- **V13** Logout captures its event, waits ~300 ms, then calls `reset()`. (G17)
- **V14** `tracing_headers` lists hostnames (page host and API host), not origins; custom HTTP clients add the headers themselves. (G18)
- **V15** `enable_recording_console_log` and `logs.captureConsoleLogs` are off unless the user approved them. (G20)
- **V16** Sensitive surfaces from the plan are covered by `maskTextSelector` or `ph-no-capture`. (G21)

## Backend
- **V17** CORS allows `X-POSTHOG-SESSION-ID`, `X-POSTHOG-DISTINCT-ID`, `X-POSTHOG-WINDOW-ID`. (G19)
- **V18** SDK request middleware is installed (ASGI, Django or Express request context). (G23)
- **V19** After auth, the server sets the authenticated ID (`identify_context` / explicit `distinctId`); tenant group comes from the authenticated user. (G24)
- **V20** Token claims and browser `identify` use the same immutable ID. (G25)
- **V21** Python client: `Posthog(token, host=..., ...)`, no `api_key=`, no `.identify(`, event-first `capture`. (G26)
- **V22** Exception capture covers the request boundary (G28) and every worker (G29).
- **V23** Worker events carry a real `distinct_id` (propagated or domain owner), no `$session_id`. (G30)
- **V24** Each process reads PostHog env vars from the file it actually loads (systemd, PM2, Compose). (G31)

## Flags and experiments
- **V25** Server-side flag checks pass `groups` for multi-tenant flags (one helper). (G33)
- **V26** Python captures that need flag values use `evaluate_flags` + `flags=`, not `send_feature_flags`. (G34)
- **V27** Every variant switch handles null. (G35)
- **V28** Local-evaluation secret is server-only and uses `secret_key` / `secretKey`. (G36)

## AI observability (LLM mode)
- **V29** Every LLM client is built from `posthog.ai.*` (or `@posthog/ai`) with the PostHog client passed in; fallbacks catch only `ImportError`. (G27)
- **V30** Each call has a user (`posthog_distinct_id` or request context), tenant group and a `posthog_trace_id` that groups one user action. 
- **V31** The approved privacy option is in place (`privacy_mode`, per-call `posthog_privacy_mode`, or `before_send` redaction). (G41)
- **V32** Streams are consumed or closed in `finally`. (G42)
- **V33** CLI subprocess calls, if any, capture `$ai_generation` manually and log capture failures. (G44)

## Docs
- **V34** `cookbook.md`, `roadmap.md`, `audit.md` exist in the output folder and use real paths.

## Live smoke test (for the user; ingestion can take 30-90 s, G09)
1. Load the app with DevTools open: requests to `<your host><prefix>/...` return 200, none blocked.
2. Sign in: a `$identify` event appears in PostHog Activity with the real user ID.
3. Trigger an API call that captures a server event: same `distinct_id` and `$session_id` as the browser.
4. Open that session's replay: browser and server events share one timeline.
5. Throw a test error in the browser and one in an API route and one in a worker task: three entries in Error Tracking, each linked to the user.
6. LLM mode: one AI action produces `$ai_generation` with model, tokens, cost and the user.
7. Sign out: the next event has a new anonymous ID. Sign in as someone else: nothing leaks across.
