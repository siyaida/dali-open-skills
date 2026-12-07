# Reverse proxy for PostHog

Verified 2026-12-07 against posthog.com/docs/advanced/proxy and its nginx, Caddy, Next.js,
Vercel and Cloudflare pages.

## Pick one

| Hosting | Use | File |
|---|---|---|
| No infra you want to touch, PostHog Cloud | **Managed reverse proxy** (free on Cloud) | below |
| Own server with nginx | nginx locations | `examples/proxy/nginx.conf` |
| Own server with Caddy | Caddy `handle_path` blocks | `examples/proxy/Caddyfile` |
| Next.js (any host) | `next.config.js` rewrites | `examples/proxy/next.config.js` |
| Vercel, non-Next | `vercel.json` rewrites | `examples/proxy/vercel.json` |
| Cloudflare in front, no origin changes | Worker on a route | `examples/proxy/cloudflare-worker.js` |

The routing rule is the same everywhere:

| Path under your prefix | Upstream (EU shown; US uses `us-assets` / `us.i`) |
|---|---|
| `<prefix>/static/*` | `https://eu-assets.i.posthog.com/static/*` |
| `<prefix>/array/*` | `https://eu-assets.i.posthog.com/array/*` |
| everything else under `<prefix>/` | `https://eu.i.posthog.com/*` (capture, `/flags`, replay, surveys) |

There is no separate `/decide` or `/flags` rule; the catch-all covers them. Specific rules go
before the catch-all where order matters (Vercel, Next.js).

Browser config for any self-hosted proxy:

```ts
posthog.init(token, {
  api_host: '/ingest',                // or 'https://e.fieldnote.example' for a subdomain proxy
  ui_host: 'https://eu.posthog.com',  // the real app, for toolbar and links
})
```

## Managed reverse proxy

1. PostHog → organization settings → managed reverse proxy → add a subdomain such as
   `e.fieldnote.example`. Avoid names containing analytics, tracking, telemetry, posthog or ph.
2. Create the CNAME it shows. On Cloudflare, set the record to **DNS only** (grey cloud).
3. Wait for the status to turn live (PostHog provisions TLS), then set
   `api_host: 'https://e.fieldnote.example'` and `ui_host` as above.

It runs on Cloudflare and PostHog does not offer it as HIPAA-compliant; use a self-hosted proxy if
that matters.

## Hardening worth doing

- Strip your app's cookies before forwarding (`proxy_set_header Cookie "";` in nginx, delete the
  `cookie` header in a Worker). PostHog does not need your session cookie.
- Forward the visitor IP (`X-Forwarded-For`) so GeoIP reflects the visitor, not your server.
- Keep `proxy_ssl_server_name on` (nginx) and set the upstream `Host` (G02).
- Prefer a path unique to your app over `/ingest` if your users run aggressive blocklists (G01).

## Check it

```bash
python "${CLAUDE_SKILL_DIR}/scripts/posthog_smoke.py" proxy https://app.fieldnote.example --prefix /ingest
```

Expect 200 and a JavaScript content type for `<prefix>/static/array.js`. Then load the app with
DevTools open: requests go to your host, never to `*.posthog.com`, and none show
`ERR_BLOCKED_BY_CLIENT`.

| Result | Likely cause |
|---|---|
| 404 | Location/rewrite missing or not reloaded (G04) |
| 502 | SNI or Host header missing (G02), or assets routed to the ingestion host (G03) |
| 521/522/525/526 | Cloudflare SSL mode vs origin (G05) |
| Nothing in origin logs | Edge routing intercepts the path (G06) |
| 308 then 200 on every call (Next.js) | Add `skipTrailingSlashRedirect: true` |
