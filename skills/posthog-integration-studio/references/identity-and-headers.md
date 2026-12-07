# Identity, groups and browser-to-server headers

The most error-prone part of any integration. Four pieces must all be present, or server events
split off from the browser person and never join the replay timeline.

1. **Browser init** through the proxy, with `tracing_headers`.
2. **Browser identity**: `identify` + `group` whenever the signed-in user resolves; `reset` on logout.
3. **Headers on every API call**: `X-POSTHOG-SESSION-ID`, `X-POSTHOG-DISTINCT-ID`
   (and `X-POSTHOG-WINDOW-ID`), allowed by CORS.
4. **Server context**: the SDK middleware reads the headers; after auth, the server sets the
   authenticated user and tenant.

## 1. Choose the distinct ID once

Use an immutable ID that both sides can see: the database user ID, or an immutable `sub`.
Never a username or email that the user can edit, never a placeholder (G15).

If the API uses JWTs whose `sub` is a username, add a claim when issuing tokens and read it first:

```python
# when issuing tokens (login and refresh)
create_access_token({"sub": user.username, "user_id": str(user.id), "tenant_id": str(user.company_id)})

# when reading them
def distinct_id_from_claims(claims: dict) -> str | None:
    uid = claims.get("user_id")
    return str(uid) if uid is not None else claims.get("sub")  # old tokens fall back until they expire
```

## 2. Browser identity

```ts
// in the app shell, whenever the authenticated user changes (runs on every mount)
if (user) {
  posthog.identify(String(user.id), { email: user.email, role: user.role });
  if (user.companyId) posthog.group('company', String(user.companyId), { name: user.companyName });
}

// logout
posthog.capture('user logged out');
await new Promise((r) => setTimeout(r, 300)); // let the queue flush (G17)
posthog.reset();
```

`posthog.register({...})` adds super properties to every later event from this browser; `reset()`
clears them, so register again after sign-in. Full example: `examples/web/use-posthog-identity.ts`.

## 3. Headers

posthog-js patches `fetch` and `XMLHttpRequest` for hosts listed in `tracing_headers`:

```ts
posthog.init(token, {
  api_host: '/ingest',
  ui_host: 'https://eu.posthog.com',
  defaults: '2026-08-30',
  tracing_headers: [window.location.hostname, 'api.fieldnote.example'], // hostnames, not origins (G18)
});
```

Axios uses XHR in browsers, so it is covered when its target host is listed. For anything else
(a custom transport, a web worker, a server-side fetch from an SSR layer), add the headers yourself:

```ts
const headers: Record<string, string> = {};
const sid = posthog.get_session_id();
const did = posthog.get_distinct_id();
if (sid) headers['X-POSTHOG-SESSION-ID'] = sid;
if (did) headers['X-POSTHOG-DISTINCT-ID'] = did;
```

CORS on the API (G19):

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,          # explicit list, not "*", when credentials are on
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["authorization", "content-type",
                   "x-posthog-session-id", "x-posthog-distinct-id", "x-posthog-window-id"],
)
```

## 4. Server context

| Backend | Install | Then, after auth |
|---|---|---|
| FastAPI / Starlette / any ASGI | `app.add_middleware(PosthogASGIMiddleware, client=ph)` from `posthog.integrations.asgi` | `identify_context(user_id)`; `tag("$groups", {...})` or pass `groups=` |
| Django | `"posthog.integrations.django.PosthogContextMiddleware"` after `AuthenticationMiddleware` | same; DRF errors: `posthog.integrations.drf.exception_handler` |
| Flask | `PosthogFlaskIntegration` from `posthog.integrations.flask` | same |
| Express | `setupExpressRequestContext(client, app)`, `setupExpressErrorHandler(client, app)` from `posthog-node` | pass the authenticated `distinctId` explicitly |

The middleware reads `X-POSTHOG-DISTINCT-ID` and `X-POSTHOG-SESSION-ID` into a request context.
Every `capture()` in that request inherits them, including AI wrapper events.

**The headers are client-controlled** (G24). They are fine for joining analytics; they are not
identity. Once your auth dependency has a verified user, overwrite the context with the real ID and
derive the tenant from the user record:

```python
from posthog import identify_context, tag

async def current_user(token: str = Depends(oauth2_scheme)) -> User:
    user = await verify_and_load(token)
    identify_context(str(user.id))                       # authenticated ID wins over the header
    tag("$groups", {"company": str(user.company_id)})    # see python-backend.md for groups on captures
    return user
```

Never send a tenant ID from the browser in a custom header and trust it on the server.

## End-to-end check

Sign in, trigger an API call that captures a server event, then in PostHog Activity:

- browser and server events share `distinct_id` and `$session_id`;
- both carry the company group;
- the replay for that session shows both.

If they differ, debug in this order: `posthog.get_session_id()` is set in the browser → the request
carries the headers (DevTools) → the CORS preflight allows them → the middleware is installed before
your routes → auth sets `identify_context` → the capture happens inside the request.
