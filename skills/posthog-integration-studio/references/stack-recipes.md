# Stack recipes

Where each piece goes, per framework. The architect picks the recipe; the implementer adapts it
to the repo's layout. If the repo vendors PostHog's agent skill
(`node_modules/posthog-js/skills/posthog-js/`), its references win for browser options.

## Browser

| Stack | Init | Identity | Proxy | Env prefix |
|---|---|---|---|---|
| Vite + React | `src/lib/posthog.ts`, called in `main.tsx` before `createRoot` | hook in the app shell after auth resolves | nginx/Caddy/Worker in front of `dist/` | `VITE_` |
| Next.js App Router | client provider `app/providers.tsx` (`'use client'`), or `instrumentation-client.ts` | hook inside the provider | `next.config.js` rewrites | `NEXT_PUBLIC_` |
| Next.js Pages Router | `pages/_app.tsx` | same | rewrites | `NEXT_PUBLIC_` |
| Create React App (incl. craco) | `src/index.js` before render | app shell | server in front of the build | `REACT_APP_` |
| Nuxt 3 | `plugins/posthog.client.ts` | store action on login + plugin on load | `routeRules` proxy or upstream | `NUXT_PUBLIC_` (runtime config) |
| SvelteKit | `src/hooks.client.ts` or root `+layout.svelte` `onMount` | root layout | upstream proxy | `PUBLIC_` |

Notes:
- Next.js: set `defaults` to a date ≥ `'2026-01-30'` (head injection, G10). Use the React provider
  from `posthog-js/react` for hooks like `useFeatureFlagEnabled`.
- Vite: static extras go in `public/` (G22).
- CRA is deprecated upstream; wiring PostHog does not require migrating it.

## Backend

| Stack | SDK | Request context | Errors | Workers |
|---|---|---|---|---|
| FastAPI / Starlette | `posthog>=8` | `PosthogASGIMiddleware` | middleware autocapture + `enable_exception_autocapture` | `PosthogCeleryIntegration` |
| Django (+DRF) | `posthog>=8` | `PosthogContextMiddleware` after auth middleware | DRF `exception_handler` | Celery integration |
| Flask | `posthog>=8` | `PosthogFlaskIntegration` | integration | Celery integration |
| Express | `posthog-node` | `setupExpressRequestContext` | `setupExpressErrorHandler` | wrap BullMQ processors, `captureException` |
| NestJS | `posthog-node` (has a NestJS entry point) | its module/interceptor | same | same |
| Next.js route handlers | `posthog-node` | read headers per request, `withContext` | `captureException` in `onRequestError` / `instrumentation.ts` | n/a |
| Rails | `posthog-ruby` | Rack middleware reading the `X-POSTHOG-*` headers | `rescue_from` + capture | Sidekiq middleware |

Server-side Node in serverless or edge runtimes: set `flushAt: 1, flushInterval: 0` or `await
client.shutdown()` before the function returns, or events are lost when the instance freezes.

## Detection heuristics (used by `studio.py detect`)

| Signal | Stack |
|---|---|
| `vite.config.*` + `src/main.*` | Vite |
| `next.config.*` + `app/` / `pages/` | Next.js App / Pages Router |
| `react-scripts` or `@craco/craco` in package.json | Create React App |
| `nuxt.config.*` | Nuxt |
| `svelte.config.*` | SvelteKit |
| `manage.py` + `settings.py` | Django |
| `fastapi` in requirements/pyproject | FastAPI |
| `flask` in requirements/pyproject | Flask |
| `express` in package.json without a frontend framework | Express |
| `Gemfile` with `rails` | Rails |
| `celery`, `rq`, `dramatiq`, `bullmq` | background workers |
| `anthropic`, `openai`, `langchain`, `google-genai` (Python) | LLM analytics mode |
