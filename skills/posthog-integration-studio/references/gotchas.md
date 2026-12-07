# PostHog integration gotchas

Every agent reads this file before it starts. Each entry says what breaks, why, and the fix.
Entries marked **observed** come from real production integrations. Entries marked **verified**
were checked against the SDK source or official docs on 2026-12-07 (posthog-js 1.457,
posthog-node 6.7, posthog Python 8.13, @posthog/ai 8.24). IDs are stable: other files cite them.

Severity: **P0** = data lost or integration broken. **P1** = degraded data. **P2** = polish.

---

## A. Network, proxy and region

### G01 (P0, observed) Ad blockers drop events sent straight to PostHog
Many users block `*.posthog.com`. Events, replays and flags never arrive and nothing errors.
**Fix:** route the SDK through your own domain: a self-hosted reverse proxy (`api_host: '/ingest'`)
or PostHog's managed reverse proxy (free on PostHog Cloud; a CNAME on your domain). Set `ui_host`
to the real app host (`https://us.posthog.com` or `https://eu.posthog.com`) so the toolbar and
"view in PostHog" links still work. PostHog advises a path or subdomain unique to your app, not
`/analytics`, `/tracking`, `/telemetry` or `/posthog`. This skill's examples use `/ingest` for
readability; rename it if you like.

### G02 (P0, observed) nginx proxy without SNI fails the TLS handshake
`proxy_pass https://eu.i.posthog.com/` without `proxy_ssl_server_name on;` sends no SNI. The
upstream presents the wrong certificate or resets the connection: 502s on `/ingest/*`.
**Fix:** `proxy_ssl_server_name on;` plus `proxy_set_header Host <upstream-host>;` in every PostHog
location block. See `proxy-configs.md`.

### G03 (P1, verified) Static assets live on a different host
`/static/*` (the SDK bundle, recorder, surveys) and `/array/*` (remote config) are served from
`us-assets.i.posthog.com` / `eu-assets.i.posthog.com`, not from the ingestion host.
**Fix:** route `<prefix>/static/` and `<prefix>/array/` to the assets host and everything else under
the prefix to the ingestion host; the specific rules go before the catch-all.

### G04 (P0, observed) nginx edits do nothing until a reload
A new file in `sites-enabled/` is not live until `nginx -t && systemctl reload nginx`. An unrelated
broken vhost makes `nginx -t` fail and blocks the reload for everyone.
**Fix:** always test then reload; if the test fails, fix the reported file first, even if it is not yours.

### G05 (P0, observed) Cloudflare SSL mode must match the origin
Flexible talks to the origin over HTTP :80. Full talks HTTPS :443 with any cert. Full (strict) needs a
valid or Cloudflare Origin CA certificate. A mismatch gives 521/522/525/526 at Cloudflare and nothing
in the origin logs.
**Fix:** read SSL/TLS → Overview before debugging nginx. With a self-signed origin cert, stay on Full
(not strict) or install an Origin CA cert first.

### G06 (P1, observed) Empty origin logs mean the request never arrived
A CNAME, Cloudflare Tunnel route, Worker route or Page Rule can intercept `/ingest/*` before it
reaches the origin.
**Fix:** check the origin access log first. Empty log = routing problem at the edge, not nginx config.

### G07 (P2, observed) `beacon.min.js` errors are not PostHog
Blocked `static.cloudflareinsights.com/beacon.min.js` comes from Cloudflare Web Analytics, which the
edge injects. It does not affect PostHog. Disable it in Cloudflare if unwanted.

### G08 (P0, verified) Cloud regions are isolated, and the Python SDK defaults to US
A project token issued in EU only works against `eu.i.posthog.com`. `Posthog(token)` with no `host`
sends to the US endpoint. The SDK does not raise; events silently go nowhere.
**Fix:** set the host explicitly on every client (browser `api_host`/`ui_host`, backend `host=`) and
check all of them against the region at Phase 0 (`studio.py check`).

### G09 (P1, observed) Ingestion delay is often 30-90 seconds
Events pass through a queue before they are queryable. A verification step that polls for 15 s fails
even though the event lands.
**Fix:** poll with a 90 s+ timeout. Run smoke checks one at a time so each has its own window.

---

## B. Browser SDK (posthog-js)

### G10 (P1, verified) Without `defaults`, you get legacy behaviour
posthog-js keeps old behaviour unless `defaults` is set. Valid values today: `'2025-05-24'`,
`'2025-11-30'`, `'2026-01-30'`, `'2026-05-30'`, `'2026-06-25'`, `'2026-08-29'`, `'2026-08-30'`,
`'latest'`, `'unset'`. `'2025-05-24'` switched SPAs to `capture_pageview: 'history_change'`;
`'2026-01-30'` made `external_scripts_inject_target: 'head'` the default, which fixes Next.js
"Hydration failed" errors.
**Fix:** pin the newest date (`'2026-08-30'` at the time of writing). Avoid `'latest'` in production:
it opts into future breaking defaults on every SDK upgrade. Check the current list in
`node_modules/@posthog/types/dist/posthog-config.d.ts` (`CONFIG_DEFAULTS_DATES`).

### G11 (P1, verified) Exception autocapture is opt-in on every SDK
`capture_exceptions: true` (posthog-js), `enable_exception_autocapture=True` (Python),
`enableExceptionAutocapture: true` (posthog-node). The names sound like defaults; they are not.

### G12 (P0, observed) Only prefixed env vars reach the browser bundle
Vite ships only `VITE_*`, Next.js only `NEXT_PUBLIC_*`, Create React App only `REACT_APP_*`,
SvelteKit only `PUBLIC_*`. A plain `POSTHOG_KEY` becomes `undefined` and `init` silently skips.
**Fix:** use the prefix, rebuild, then confirm the `phc_` token is in the built assets
(`posthog_smoke.py bundle dist/`).

### G13 (P0, verified) A secret key in the bundle is a leaked admin credential
Personal API keys (`phx_`) and project secret API keys (`phs_`) can read or change project data.
Giving one a public prefix ships it to every visitor.
**Fix:** only `phc_` project tokens go to the browser. `posthog_smoke.py bundle` fails on any
`phx_` or `phs_`.

### G14 (P1, observed) Identity must be re-applied on every mount
`identify` persists in storage, but captures fired before rehydration on a fresh load can land as
anonymous.
**Fix:** call `identify()` (and `group()`) in the app shell every time the signed-in user resolves.
Same ID twice is a no-op.

### G15 (P0, verified) Never identify with a placeholder or a mutable field
`identify('anonymous')`, `''`, `'unknown'` or a synthetic ID merges unrelated people into one
person. Usernames and emails change, which splits one person into two.
**Fix:** identify with an immutable ID (database user ID or an immutable `sub`). Skip `identify()`
when no real ID exists; omit missing properties instead of sending fallbacks.

### G16 (P1, observed) `group()` is per-session state, not a one-time call
A new device or a `reset()` loses the group. Group-targeted flags and group insights go blank.
**Fix:** call `posthog.group('company', tenantId)` in the same place as `identify()`, every time.

### G17 (P1, observed) `reset()` right after a capture can lose the capture
The logout event may still be queued when `reset()` clears identity.
**Fix:** capture `user logged out`, wait about 300 ms, then `posthog.reset()`. In scripted
multi-user sequences, also wait after `reset()` + `identify()` before the next capture.

### G18 (P0, verified) `tracing_headers` takes hostnames, not origins
The browser SDK adds `X-POSTHOG-SESSION-ID`, `X-POSTHOG-DISTINCT-ID` and `X-POSTHOG-WINDOW-ID` only
to requests whose `new URL(url).hostname` is in the list. `[window.location.origin]` is
`https://app.fieldnote.example` and never matches, so no headers are sent.
**Fix:** `tracing_headers: [window.location.hostname, 'api.fieldnote.example']`. The old option
`__add_tracing_headers` is deprecated; use `tracing_headers`. For axios or custom clients outside
fetch/XHR patching, add the headers yourself from `posthog.get_session_id()` and
`posthog.get_distinct_id()`.

### G19 (P0, observed) CORS silently drops the tracing headers
Custom headers trigger a preflight. If the API does not allow them, the browser never sends the
real request with them, and server events lose their session.
**Fix:** add `X-POSTHOG-SESSION-ID`, `X-POSTHOG-DISTINCT-ID`, `X-POSTHOG-WINDOW-ID` to the API's
allowed headers (header names are case-insensitive).

### G20 (P1, verified) Console log recording can capture secrets
`enable_recording_console_log: true` overrides the project's server-side setting and records every
`console.*` call, including tokens libraries print.
**Fix:** ask before enabling it. Same for `logs.captureConsoleLogs`.

### G21 (P1, observed) Replay masks inputs, not rendered text
`maskAllInputs` (on by default) hides form values. Text in `div`, `p`, `pre`, markdown or
`dangerouslySetInnerHTML` is recorded as-is. Recordings made before you add masking stay unmasked.
**Fix:** `session_recording.maskTextSelector` for sensitive containers (or the `ph-no-capture` class
to drop an element entirely). List the sensitive surfaces in the plan.

### G22 (P2, observed) `vite build` wipes `dist/`
A sanity page or verification file copied into `dist/` disappears on the next build.
**Fix:** put static extras in `public/`; Vite copies them on every build.

---

## C. Backend SDKs

### G23 (P0, verified) Backend SDKs know nothing about the browser session
Server `capture()` calls have no `$session_id` unless you supply it, so server events never appear
in the replay timeline and may land on a separate anonymous person.
**Fix:** let the browser send tracing headers (G18) and install the SDK's request-context middleware:
Python `posthog.integrations.asgi.PosthogASGIMiddleware` (FastAPI, Starlette, Litestar) or
`posthog.integrations.django.PosthogContextMiddleware`; Node `setupExpressRequestContext(client, app)`.
They read the headers into a context that every `capture()` in the request inherits. Do not hand-roll
a ContextVar middleware on current SDKs.

### G24 (P0, verified) Tracing headers are client-controlled
Anyone can send `X-POSTHOG-DISTINCT-ID: <someone else>`. The SDK docs say so: they are analytics
context, not authentication.
**Fix:** after auth runs, call `identify_context(<authenticated user id>)` (Python) or pass the
authenticated `distinctId` (Node). Derive the tenant group from the authenticated user, not from a
client header. Never use a tracing header for authorization or flag decisions that gate access.

### G25 (P0, observed) JWT `sub` = username splits people in two
The browser identifies with `String(user.id)`; the backend reads `sub` (the username). PostHog sees
two persons; funnels that cross the API break.
**Fix:** add an immutable `user_id` claim when issuing tokens and have the server prefer it, falling
back to `sub` for tokens issued before the change. Or identify the browser with the same field the
server reads. Old tokens fix themselves when they expire.

### G26 (P0, verified) Python SDK API changed: `api_key=`, `identify()`, positional `capture()`
Code written for posthog-python 3.x breaks on the 6+ line (8.13 today):
`Posthog(api_key=...)` raises `TypeError` (the first parameter is `project_api_key`, everything after
`host` is keyword-only); there is no `identify()` method (use `set()` / `set_once()` or `$set`);
`capture()` takes the event first: `capture("invoice paid", distinct_id=..., properties=...)`.
**Fix:** pin `posthog>=8` and migrate with `python-sdk-migration.md`.

### G27 (P0, verified) LLM wrappers moved to `posthog.ai.*`
`from posthog.openai import ...` no longer exists. Wrappers that catch every exception and fall back
to the plain client hide the `ImportError`: calls work, no AI events arrive.
**Fix:** `from posthog.ai.openai import OpenAI` / `from posthog.ai.anthropic import Anthropic`.
Catch only `ImportError` in fallbacks and log it at warning level.

### G28 (P0, observed) FastAPI exception handlers are unreliable behind `BaseHTTPMiddleware`
A `BaseHTTPMiddleware` in the chain can swallow exceptions before `@app.exception_handler(Exception)`
runs, so some 500s never reach your capture code.
**Fix:** capture where the exception surfaces. The SDK's ASGI middleware is pure ASGI (not
`BaseHTTPMiddleware`) and captures unhandled exceptions itself (`capture_exceptions`). If you must
keep a custom middleware, capture inside its `try/except` around `call_next`, then re-raise.

### G29 (P0, verified) Worker exceptions never reach web middleware
Celery (and RQ, Dramatiq, BullMQ) run in other processes. Their failures are invisible to request
middleware and to most autocapture.
**Fix:** `PosthogCeleryIntegration().instrument()` in both the web process and every worker. It
captures task failures, emits lifecycle events and carries distinct ID, session ID and tags from the
producer to the worker. For other queues, wrap task bodies and call `capture_exception()`.

### G30 (P1, observed) Background events default to an anonymous person
A beat-scheduled or retried task has no request context, so its events have no user.
**Fix:** propagate context when the task is published inside a request (Celery integration does
this), pass `distinct_id` as a task argument, or fall back to the domain owner
(`pipeline.created_by`). Leave `$session_id` off worker events: there is no browser session.

### G31 (P0, observed) systemd reads exactly the `EnvironmentFile=` it is told to
Variables added to `backend/.env` never reach a unit whose `EnvironmentFile=` points elsewhere.
PM2, Docker Compose and Kubernetes each have their own env source too.
**Fix:** `systemctl cat <unit> | grep EnvironmentFile`, add the vars there, then confirm on the live
process: `tr '\0' '\n' < /proc/<pid>/environ | grep '^POSTHOG' | cut -d= -f1` (names only).

### G32 (P2, verified) The Python SDK has no log handler or log exporter
There is no PostHog `logging.Handler` and no `PostHogLogExporter` class in posthog-python. Older
write-ups that import one fail with `ModuleNotFoundError`.
**Fix:** for Python logs, use the standard OpenTelemetry `OTLPLogExporter` pointed at
`https://<region>.i.posthog.com/i/v1/logs` with `Authorization: Bearer <phc_ token>` (see
`surveys-logs-workflows.md`). posthog-js (1.368+) and posthog-node (5.65+) have native logs: the
`logs` init option and `posthog.logger` / `captureLog()`.

---

## D. Flags, experiments, surveys, groups

### G33 (P0, observed) Server-side flag checks ignore groups unless you pass them
Python and Node do not carry groups between calls. `feature_enabled("flag", user_id)` evaluates a
company-targeted rollout without a company and returns false for everyone.
**Fix:** always pass `groups={"company": tenant_id}` (one helper does it for every call site).
posthog-js sends the groups set by `posthog.group()` automatically.

### G34 (P1, verified) `send_feature_flags=True` is deprecated in Python
It fires a hidden `/flags` request on capture and can attach different values than the ones your code
branched on.
**Fix:** `flags = posthog.evaluate_flags(distinct_id, groups=...)`, branch on
`flags.is_enabled(...)` / `flags.get_flag(...)`, then `capture(..., flags=flags)`. One `/flags` call
per request, and events carry exactly what the code used.

### G35 (P1, observed) A draft experiment's flag returns null
Until the experiment is launched, `get_feature_flag()` returns `None` / `undefined`.
**Fix:** every variant switch handles the null case and renders control.

### G36 (P1, verified) Local evaluation needs a secret the browser must never see
Server-side local evaluation fetches flag definitions with a secret key and polls every 30 s. Without
it, every check is a network call. The option was renamed: Python `secret_key=` (old
`personal_api_key=` still works but is deprecated), Node `secretKey` (old `personalApiKey`). Either
a personal API key (`phx_`) or a project secret API key (`phs_`) works. Cohort-based conditions can
still need remote evaluation.
**Fix:** set it only on servers; keep it out of any public env prefix (G13).

### G37 (P2, verified) `evaluation_environments` was renamed
posthog-js now uses `evaluation_contexts`; the old name is deprecated. `flags_api_host` lets you
route `/flags` through a separate proxy when kill switches must survive analytics blocking.

### G38 (P1, observed) Surveys created through the API or MCP may lose their trigger conditions
In a real run, a survey created with the MCP `survey-create` tool had no event trigger, so it never
showed. Setting the conditions with a follow-up update fixed it.
**Fix:** after creating a survey by API, read it back and confirm `conditions` and `start_date`; set
them with an update call if missing. Creating PostHog resources needs the user's approval.

### G39 (P1, verified) Group analytics is a paid add-on
`group()` calls are harmless on plans without it, but group insights and group-targeted flags need
the add-on (usage-priced with a free monthly allowance at the time of writing; check
posthog.com/pricing).
**Fix:** say so at the approval gate when the tenant model is multi-tenant.

### G40 (P2, observed) Person properties update asynchronously
A property set in `identify()` may not be filterable for a while.
**Fix:** for real-time tenant scoping, use group properties or event properties, not person properties.

---

## E. LLM analytics (PostHog now calls the product "AI Observability")

### G41 (P0, verified) Wrappers send full prompts and outputs by default
`$ai_generation` carries `$ai_input` and `$ai_output_choices`. For contracts, tender documents,
health or legal data, that ships the content to your analytics store.
**Fix:** decide at the gate: full content, metadata only (`privacy_mode=True` on the PostHog client,
or `posthog_privacy_mode=True` per call), or per-operation redaction in `before_send`.

### G42 (P1, observed) Streams must be consumed for the event to fire
The wrapper emits after the stream completes. An abandoned stream may emit nothing.
**Fix:** iterate to the end or close the stream in a `finally`.

### G43 (P1, observed) Unknown models show tokens but no cost
Costs come from PostHog's price table. Fine-tuned, self-hosted or brand-new models may be missing.
**Fix:** set custom pricing in project settings or pass a cost override in `posthog_properties`.

### G44 (P1, observed) Subprocess LLM calls cannot be wrapped
Apps that shell out to a CLI (for example `claude -p --output-format json`) bypass the SDK wrappers.
**Fix:** capture `$ai_generation` manually from the CLI's JSON result (`llm-analytics.md`, CLI
fallback), metadata only, and log capture failures at warning level instead of `pass`.

---

## Symptom → likely cause

| Symptom | Check first |
|---|---|
| `ERR_BLOCKED_BY_CLIENT` on `*.posthog.com` | G01 |
| 502 on `/ingest/*` | G02, G03 |
| 521/522/525/526 from Cloudflare, empty origin log | G05, G06 |
| nginx change "does not apply" | G04 |
| No events at all, no errors | G08, G12 |
| Server events on an anonymous person / not in replay | G18, G19, G23, G25 |
| Two persons for one user | G15, G25 |
| Next.js "Hydration failed" | G10 |
| Flag false for everyone server-side | G33 |
| Flag null for everyone | G35 |
| Events missing `$feature/...` properties | G34 |
| Survey never shows | G38 |
| LLM calls work, no `$ai_generation` | G27, G42 |
| `$ai_generation` without cost | G43 |
| Worker errors missing from Error Tracking | G29 |
| `TypeError: ... unexpected keyword argument 'api_key'` | G26 |
| Env var "set" but app says missing | G31 |
| Verification flaky | G09 |
