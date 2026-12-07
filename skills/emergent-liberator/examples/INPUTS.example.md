# Deployment inputs: Fieldnote

Template for `DEPLOYMENT_INPUTS.md`. The deploy role fills the rows from `config_report.json`; the
user fills the values, copies them into `.env.production`, then runs `scripts/deploy.sh --dry-run`
and `scripts/deploy.sh`. Example values use reserved names (`*.example`, `203.0.113.x`).

## 0. Rotate these first (leaked secrets)

Present only if the audit found committed keys. Untracking them in the liberated repo does not
remove them from the original repo's git history, so rotate each one at its provider before
deploying.

| Key | Found in | Rotate at |
|---|---|---|
| `OPENAI_API_KEY` | `backend/.env` (committed) | https://platform.openai.com/api-keys |
| `STRIPE_API_KEY` | `backend/.env` (committed) | https://dashboard.stripe.com/apikeys |

## 1. Server and domain (deploy.env)

| Field | Value | Notes |
|---|---|---|
| `VPS_HOST` | | e.g. `203.0.113.10` |
| `VPS_USER` | | non-root sudo user, e.g. `deploy` |
| `APP_DIR` | | e.g. `/opt/fieldnote` |
| `DOMAIN` | | e.g. `app.fieldnote.example`; the DNS A record must point at `VPS_HOST` first |

## 2. Environment (.env.production)

### Core

| Variable | Required | Where to get it | What breaks without it |
|---|---|---|---|
| `DOMAIN` | yes | same as above | Caddy will not start |
| `CADDY_EMAIL` | yes | an inbox you read | Caddy will not start; no certificate expiry notices |
| `PUBLIC_BASE_URL` | yes | `https://` + domain | OAuth and payment return URLs point at the wrong host |
| `DB_NAME` | yes | choose, e.g. `fieldnote` | backend will not start |
| `CORS_ORIGINS` | yes | `https://` + domain; never `*` | browser calls from other origins fail |
| `JWT_SECRET` (or the app's own name) | if the app issues JWTs | `openssl rand -hex 32` | login fails; rotating it logs everyone out |

### AI providers (only those the app calls)

| Variable | Required | Where to get it | What breaks without it |
|---|---|---|---|
| `OPENAI_API_KEY` | if OpenAI models are used | https://platform.openai.com/api-keys | chat and image features return errors |
| `ANTHROPIC_API_KEY` | if Claude models are used | https://console.anthropic.com/settings/keys | same |
| `GEMINI_API_KEY` | if Gemini models are used | https://aistudio.google.com/apikey | same |

Set a monthly spending limit in each provider console before going live.

### Payments (if the app takes payments)

| Variable | Required | Where to get it | What breaks without it |
|---|---|---|---|
| `STRIPE_API_KEY` | yes | Stripe dashboard, API keys | checkout fails |
| `STRIPE_WEBHOOK_SECRET` | yes | Stripe dashboard, Webhooks, endpoint `https://<domain>/api/<webhook path>` | paid orders never confirm |

### Google sign-in (if Emergent auth was replaced)

| Variable | Required | Where to get it | What breaks without it |
|---|---|---|---|
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | yes | Google Cloud Console, OAuth client (web); redirect URI `https://<domain>/api/auth/google/callback` | sign-in fails |
| `SESSION_SECRET` | yes | `openssl rand -hex 32` | sign-in fails |
| `SESSION_COOKIE_SECURE` | yes | `true` | users are logged out on every request if wrong |

## 3. Decisions you still owe

Items the agents marked `needs_spec` (business rules, provider choices). Each one: what it is,
where in the code, options.

## 4. Pre-flight

See `DEPLOY.md`: DNS resolves, ports 80 and 443 open, Docker installed, `.env.production` has no
`REPLACE_ME`, leaked keys rotated, provider spending limits set, backup destination chosen.
