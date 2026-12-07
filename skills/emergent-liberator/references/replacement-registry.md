# Replacement registry

The contract between wave-2 agents. Because they run in parallel and cannot talk to each other,
module paths, class names and env var names are fixed here, and every agent uses them as written.

Versions below were the latest on PyPI on 2026-12-07. Before pinning, the dependency replacer
checks the current release (`python -m pip index versions <pkg>`) and proves the set resolves
(`pip install --dry-run -r backend/requirements.txt`). Pin with `==`.

## Fixed names

| What | Fixed value |
|---|---|
| Backend shim package | `backend/selfhost/` (`__init__.py` + modules below), imported as `selfhost.<module>` (uvicorn runs from `backend/`) |
| Frontend shim folder (only if needed) | `frontend/src/selfhost/` |
| Shim tests | `backend/tests/test_selfhost_*.py` |
| LLM shim | `selfhost.llm_chat`: `LlmChat`, `UserMessage`, `ImageContent`, `FileContentWithMimeType`, `OpenAIImageGeneration` |
| Stripe shim | `selfhost.stripe_checkout`: `StripeCheckout`, `CheckoutSessionRequest`, `CheckoutSessionResponse`, `CheckoutStatusResponse`, `WebhookEventResponse` |
| Google sign-in | `selfhost.google_auth.install_google_auth(app, db)` |
| Health route | `GET /api/health` returning `{"status": "ok"}`; added to `server.py` by the dependency replacer if missing |

Templates for all three shims are in `${CLAUDE_SKILL_DIR}/examples/selfhost/`. The stub builder
copies them, trims what the app does not use, and adapts field names to the app's call sites.

## Env var contract

| Variable | Replaces | Used by |
|---|---|---|
| `MONGO_URL`, `DB_NAME` | same names (keep) | backend |
| `CORS_ORIGINS` | same name; `*` is not allowed in production | backend |
| `PUBLIC_BASE_URL` | Emergent preview URL | backend (OAuth redirect, Stripe return URLs) |
| `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY` | `EMERGENT_LLM_KEY` | `selfhost.llm_chat` (only the providers the app calls) |
| `LLM_MAX_TOKENS` | none (Anthropic requires `max_tokens`) | `selfhost.llm_chat`, default 4096 |
| `STRIPE_API_KEY`, `STRIPE_WEBHOOK_SECRET` | same `STRIPE_API_KEY` name; Emergent test keys do not work | `selfhost.stripe_checkout` |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `SESSION_SECRET`, `SESSION_COOKIE_SECURE` | Emergent auth | `selfhost.google_auth` |
| `UPLOAD_DIR` | hardcoded `/app/backend/uploads` style paths | backend, mapped to a Docker volume |
| `REACT_APP_BACKEND_URL` | Emergent preview URL | frontend build; **empty string** for same-origin |

The app's own existing variables (for example `JWT_SECRET`, `SECRET_KEY`) keep their names.

## LLM: `emergentintegrations.llm.*`

| Option | When | Pins (2026-12-07) |
|---|---|---|
| **A. Shim on official SDKs (default)** | the app calls OpenAI, Anthropic and/or Gemini | `openai==3.65.0`, `anthropic==2.17.0`, `google-genai==3.7.0` (only the ones used) |
| B. Shim on LiteLLM | the app uses providers beyond those three | `litellm==1.112.2` (`emergentintegrations` itself wraps a LiteLLM fork) |
| C. Rewrite call sites to the SDKs | after liberation, as a cleanup | same as A |

Import rewrite (dependency replacer):

```python
# before
from emergentintegrations.llm.chat import LlmChat, UserMessage
# after
from selfhost.llm_chat import LlmChat, UserMessage
```

and `api_key=os.environ.get('EMERGENT_LLM_KEY')` becomes `api_key=None` (the shim reads the
provider key itself). Remove the `emergentintegrations` line and the
`--extra-index-url https://d33sy5i8bnduwe.cloudfront.net/simple/` line from `requirements.txt`.

Notes:
- Do not use `google-generativeai`; its support ended 2025-11-30. Use `google-genai`.
- Model IDs in the app are passed through. Some will be retired; list every model ID in the
  report so the user can check them against the provider's current model list.
- Video generation (`OpenAIVideoGeneration`, `GeminiVideoGeneration`) and realtime chat have no
  shim here: mark them `needs_spec`.
- Tests mock the SDK clients (`examples/selfhost/test_llm_chat.py`). No test calls a real model.

## Payments: `emergentintegrations.payments.stripe.checkout`

Shim on the official SDK: `stripe==17.1.0`, using `stripe.StripeClient(key).v1.checkout.sessions`
(the non-`v1` service paths are deprecated in 17.x) and `stripe.Webhook.construct_event`.

```python
from selfhost.stripe_checkout import StripeCheckout, CheckoutSessionRequest
```

Webhooks need `STRIPE_WEBHOOK_SECRET` and a webhook endpoint configured in the user's Stripe
dashboard; the shim refuses unsigned events. Return URLs are built from `PUBLIC_BASE_URL`, not from
`request.base_url` (behind Caddy that can be `http://backend:8000`).

## Auth

| Found | Replacement | Pins |
|---|---|---|
| Emergent-managed Google sign-in (`auth.emergentagent.com`, `X-Session-ID`) | `selfhost.google_auth`: own Google OAuth client with Authlib; same `users` / `user_sessions` collections and `session_token` cookie | `authlib==1.9.11`, `httpx2==2.18.0` (Authlib 1.9 deprecates its plain `httpx` fallback), `itsdangerous==2.2.0` |
| Own JWT with `python-jose` | keep for liberation; later move to PyJWT (`jwt.encode` / `jwt.decode(..., algorithms=[...])`, `jwt.PyJWTError`) because python-jose is unmaintained | `pyjwt==2.15.1` |
| `passlib[bcrypt]` | keep the exported pins; if the resolver pulls `bcrypt>=5` and hashing breaks, either pin the bcrypt version the export used or move to `pwdlib` with both hashers so old hashes still verify: `PasswordHash((Argon2Hasher(), BcryptHasher()))` | `pwdlib[argon2,bcrypt]==0.4.2` |
| `fastapi-users` | keep; it is in maintenance mode | `fastapi-users==15.0.5` |

If the user does not want Google sign-in, the alternative is email and password on the app's own
JWT code; that is a product decision (`needs_spec`), not something the agents choose.

## Database driver

Motor is deprecated (end of life 2026-05-14, critical fixes until 2027-05-14). Pre-flight choice:

- **Migrate (default when Motor use is plain client + collections):**
  `from motor.motor_asyncio import AsyncIOMotorClient` becomes `from pymongo import AsyncMongoClient`;
  `client.close()` becomes `await client.close()` in the shutdown handler. Query code
  (`await db.x.find_one(...)`, `await cursor.to_list(1000)`) stays. Pin `pymongo==4.20.2`, remove `motor`.
- **Keep Motor** (`motor==3.7.1`) when the app uses GridFS through Motor or other Motor-only APIs;
  record the migration as a follow-up.

Tests that used `mongomock-motor` only work with Motor; with PyMongo Async the test runner uses a
disposable MongoDB container.

## Storage and other services

- Files written under `/app/...` go to `UPLOAD_DIR` (default `backend/uploads`), mounted as a Docker
  volume so they survive rebuilds. S3-compatible storage (`boto3==1.44.19`) only if the user asks.
- Apps that already use a vendor's official SDK with their own key (Supabase `supabase==2.34.1`,
  Airtable `pyairtable==3.5.1`, Slack `slack-sdk==3.49.0`, and so on) need no replacement; the
  config normalizer documents their variables.

## Paths, CORS, frontend URL

```python
# /app paths
from pathlib import Path
ROOT_DIR = Path(__file__).resolve().parent            # backend/
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", ROOT_DIR / "uploads"))

# CORS: explicit origins; refuse "*" together with credentials
origins = [o.strip() for o in os.environ["CORS_ORIGINS"].split(",") if o.strip()]
```

Frontend: keep `` `${process.env.REACT_APP_BACKEND_URL}/api` `` and build with
`REACT_APP_BACKEND_URL=""` behind Caddy. If the code has no fallback, change it to
`process.env.REACT_APP_BACKEND_URL ?? ""` so an unset variable does not become `undefined/api`.
Remove scripts, badges and links that load from Emergent hosts in `public/index.html`.

## Platform leftovers

| Item | Action |
|---|---|
| `.emergent/` | read `cron/` and `system_deps.txt` into the report (cron jobs become a compose service or host cron; system packages go into the Dockerfile), then delete |
| supervisor references | replaced by the Dockerfile `CMD` and compose `restart:` |
| `test_result.md`, `test_reports/` | delete, or keep under `docs/emergent-history/`; user's choice in pre-flight |
| `backend_test.py` and tests calling the preview URL | point them at `http://localhost:8000` via `TEST_BASE_URL`, or a FastAPI `TestClient` |
| `memory/test_credentials.md`, `auth_testing.md` | untrack, list in the rotation warning |
