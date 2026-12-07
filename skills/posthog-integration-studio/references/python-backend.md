# Python backend: SDK setup, middleware, workers, migration

Verified against posthog 8.13.0 source (2026-12-07). Pin `posthog>=8,<9` and re-check this file
against the installed version's docstrings when a new major appears.

## One client per process

```python
# app/observability/posthog_client.py  (full version: examples/python/posthog_client.py)
import os
from posthog import Posthog

def build_posthog() -> Posthog | None:
    token = os.getenv("POSTHOG_PROJECT_TOKEN")
    if not token:
        return None                                   # analytics off, app still runs
    return Posthog(
        token,                                        # first positional arg: project_api_key
        host=os.environ["POSTHOG_HOST"],              # no default to US by accident (G08)
        enable_exception_autocapture=True,            # opt-in (G11)
        secret_key=os.getenv("POSTHOG_SECRET_KEY"),   # local flag evaluation; server only (G36)
        privacy_mode=os.getenv("POSTHOG_AI_PRIVACY", "1") == "1",  # AI content off unless approved (G41)
        disabled=os.getenv("APP_ENV") == "test",
    )
```

Call `ph.shutdown()` on process exit (FastAPI lifespan, `atexit`) so queued events flush.

## API changes from posthog-python 3.x (G26)

| Old | Now |
|---|---|
| `Posthog(api_key=..., host=...)` | `Posthog(token, host=..., ...)`; arguments after `host` are keyword-only |
| `posthog.capture(distinct_id, event, properties)` | `capture(event, distinct_id=..., properties=..., groups=...)` |
| `posthog.identify(distinct_id, props)` | `set(distinct_id=..., properties=...)`, `set_once(...)`, or `$set` in properties |
| `send_feature_flags=True` in the constructor | gone; per capture it is deprecated: use `evaluate_flags()` + `flags=` (G34) |
| `personal_api_key=` | `secret_key=` (old name still accepted, deprecated) |
| `from posthog.openai import OpenAI` | `from posthog.ai.openai import OpenAI` (G27) |
| Hand-written ContextVar middleware | `new_context()`, `identify_context()`, `set_context_session()`, `tag()`, `@scoped()`, and the framework integrations below |

Migration order: bump the pin, fix the constructor, replace `identify`, convert positional
`capture` calls to keywords, fix AI imports, then run the test suite.

## Request context (G23, G24, G28)

```python
from fastapi import FastAPI
from posthog.integrations.asgi import PosthogASGIMiddleware

app = FastAPI(lifespan=lifespan)
app.add_middleware(PosthogASGIMiddleware, client=ph)
```

`PosthogASGIMiddleware` is plain ASGI (not `BaseHTTPMiddleware`). For every HTTP or WebSocket
request it opens a context, reads `X-POSTHOG-DISTINCT-ID` / `X-POSTHOG-SESSION-ID`, adds request
properties, and captures unhandled exceptions. Options worth knowing:

- `capture_exceptions=False` if another layer already reports them.
- `request_filter=lambda scope: scope["path"] != "/healthz"` to skip noise.
- `extra_properties=lambda scope: {...}` to add properties per request.
- `capture_tracing_headers=False` to ignore the client headers entirely.

Then set the authenticated user inside your auth dependency (`identify-and-headers.md`).

Django: add `"posthog.integrations.django.PosthogContextMiddleware"` after
`AuthenticationMiddleware`. Flask: `PosthogFlaskIntegration`. DRF exceptions:
`"EXCEPTION_HANDLER": "posthog.integrations.drf.exception_handler"`.

If the app keeps a custom `BaseHTTPMiddleware` (for example for logging), do not rely on
`@app.exception_handler(Exception)` for capture; capture inside the middleware's `except` and
re-raise (G28).

## Groups on server events

`capture(..., groups={"company": tenant_id})` merges into `$groups`. Inside a request you can tag
once: `tag("$groups", {"company": tenant_id})`. For flag checks, always pass `groups=` (G33):

```python
def flags_for(user) -> "FeatureFlagEvaluations":
    return ph.evaluate_flags(str(user.id), groups={"company": str(user.company_id)})
```

## Workers (G29, G30)

```python
# celery_app.py — run in the web process AND in every worker
from posthog.integrations.celery import PosthogCeleryIntegration

integration = PosthogCeleryIntegration(client=ph)   # capture_exceptions=True by default
integration.instrument()
```

It emits task lifecycle events (`published`, `started`, `success`, `failure`, `retry`) with task
name, queue, retries and duration, captures failures, and carries distinct ID, session ID, tags
and context options from the producer to the worker. Set `capture_task_lifecycle_events=False` if
the volume is not worth it, or filter with `task_filter`.

For tasks started by beat or retried without context, resolve a user yourself:

```python
did = distinct_id or (pipeline.created_by and str(pipeline.created_by))
if did:
    ph.capture("tender pipeline failed", distinct_id=did, groups={"company": str(pipeline.company_id)})
```

Do not invent a placeholder like `"server"` as a distinct ID for user-facing events (G15); omit
`distinct_id` outside a context to send a personless event instead.

For RQ, Dramatiq, Arq: wrap the task body, `ph.capture_exception(exc, distinct_id=...)`, re-raise.

## Environment per process (G31)

- systemd: `systemctl cat api.service | grep EnvironmentFile`; put the vars in that file.
- Compose: `env_file:` per service; workers need the same PostHog vars as the API.
- Check the live process by name only:
  `tr '\0' '\n' < /proc/$(pgrep -f 'uvicorn' | head -1)/environ | grep '^POSTHOG' | cut -d= -f1`

## Logs

There is no PostHog log handler for Python (G32). Use OpenTelemetry's OTLP log exporter with
endpoint `https://<region>.i.posthog.com/i/v1/logs` and header `Authorization: Bearer <phc_ token>`;
details in `surveys-logs-workflows.md`.
