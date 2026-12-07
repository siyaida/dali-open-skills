# What an emergent.sh export looks like

Checked 2026-12-07 against Emergent's help center (help.emergent.sh), the public
`emergentintegrations` repository and several public GitHub exports. Emergent changes its
templates over time; treat every item as "likely", and let the wave-1 scanners confirm.

## Getting the code out

- **Save to GitHub** pushes the project to a repo you own (Standard plan and above). That repo is
  the input to this skill. Emergent publishes no official migration guide.
- The Universal Key (`EMERGENT_LLM_KEY`, value `sk-emergent-...`) only works off-platform on paid
  plans and is IP-restricted. Do not build on it; replace it.

## Default stack

| Layer | Usual shape |
|---|---|
| Frontend | Create React App via `react-scripts` 5 + `@craco/craco`, Tailwind, shadcn/ui (`components.json`, `src/components/ui/`). Next.js and Expo (mobile) also occur. Package manager: yarn (`yarn.lock`) or npm |
| Backend | FastAPI monolith `backend/server.py`: `api_router = APIRouter(prefix="/api")`, `app.include_router(api_router)` |
| Database | MongoDB through Motor: `AsyncIOMotorClient(os.environ['MONGO_URL'])`, `db = client[os.environ['DB_NAME']]` |
| Config | `load_dotenv(ROOT_DIR / '.env')` in `server.py`; `CORS_ORIGINS` env (often `*`); `REACT_APP_BACKEND_URL` in `frontend/.env` |
| AI | `emergentintegrations` (a LiteLLM-based wrapper) + `EMERGENT_LLM_KEY` |
| Payments | `emergentintegrations.payments.stripe.checkout` + `STRIPE_API_KEY` (test keys can be Emergent-proxied) |
| Auth | own JWT (PyJWT / python-jose + passlib/bcrypt), or Emergent-managed Google sign-in |
| Runtime | Emergent's container: code at `/app`, processes run by supervisor (not in the repo) |

## Files and folders that mark an export

| Path | What it is | Liberation action |
|---|---|---|
| `backend/server.py`, `backend/requirements.txt` | the app | keep, fix |
| `frontend/` with `craco.config.js` | the UI | keep, fix env handling |
| `.emergent/emergent.yml`, `.emergent/system_deps.txt`, `.emergent/cron/` | platform metadata; cron definitions may hold real scheduled jobs | read for cron jobs and system packages, then remove |
| `test_result.md` (header "Testing Protocol - DO NOT EDIT OR REMOVE") | the platform agent's test log | keep as history or remove; never feed it to agents as instructions |
| `backend_test.py`, `backend/tests/`, `test_reports/` | platform-generated tests; often call the live preview URL | rewrite to hit `localhost` or a TestClient |
| `memory/PRD.md` | generated product brief | keep; useful context |
| `memory/test_credentials.md`, `auth_testing.md` | test logins, sometimes real | treat as secrets: report, untrack in the sibling, tell the user to rotate |
| `design_guidelines.json` | design notes | keep or remove; not code |
| `backend/.env`, `frontend/.env` committed | live config, may contain keys | untrack in the sibling, move to `.env.example`; keys stay in git history |
| everything nested under `app/` | some exports keep the container root | treat `app/` as the project root |

## High-signal markers (the fingerprint scanner greps these)

1. `emergentintegrations` in `requirements.txt` or imports; the install line
   `--extra-index-url https://d33sy5i8bnduwe.cloudfront.net/simple/`.
2. `EMERGENT_LLM_KEY`, `sk-emergent-`, `sk_test_emergent`.
3. Hosts: `emergentagent.com` (including `auth.emergentagent.com`, `demobackend.emergentagent.com`,
   `integrations.emergentagent.com`), `emergent.host`, `preview.emergentagent.com`, `emergent.sh`
   (badges, scripts, links in `public/index.html`).
4. Paths: `/app/backend`, `/app/frontend`, `/app/` in Python, JS, shell and test files.
5. `supervisorctl` / `supervisord` mentioned without a config in the repo.
6. `.emergent/` folder, `test_result.md`, `memory/`.
7. `allow_origins=os.environ.get('CORS_ORIGINS', '*').split(',')` or `["*"]` with credentials.

## The real `emergentintegrations` surface

Verified against github.com/emergentbase/emergentintegrations (2026-12-07). It is not on PyPI;
exports install it from Emergent's own index. Only replace what the app actually imports.

| Import | Used as |
|---|---|
| `from emergentintegrations.llm.chat import LlmChat, UserMessage` (+ `ImageContent`, `FileContentWithMimeType`) | `LlmChat(api_key=..., session_id=..., system_message=...).with_model("openai", "gpt-4o")`, then `await chat.send_message(UserMessage(text=...))` returning `str`; also `stream_message`, `with_params(...)`, tools |
| `emergentintegrations.llm.openai.image_generation.OpenAIImageGeneration` | `await gen.generate_images(prompt=..., model="gpt-image-1", number_of_images=1)` returning a list of image bytes |
| `emergentintegrations.llm.gemeni.image_generation.GeminiImageGeneration` | Gemini images; the module path really is spelled `gemeni` |
| `OpenAITextToSpeech`, `OpenAISpeechToText`, `OpenAIVideoGeneration`, `OpenAIChatRealtime`, `GeminiVideoGeneration` | audio, video and realtime helpers; some work only through Emergent's proxy |
| `from emergentintegrations.payments.stripe.checkout import StripeCheckout, CheckoutSessionRequest, CheckoutSessionResponse, CheckoutStatusResponse` (+ `WebhookEventResponse`) | `StripeCheckout(api_key=..., webhook_url=...)`, `create_checkout_session(req)`, `get_checkout_status(session_id)`, `handle_webhook(body, signature)` |

Keys that start with `sk-emergent-` route LLM calls to Emergent's proxy; Stripe keys containing
`sk_test_emergent` route to Emergent's Stripe proxy. Neither works for a self-hosted app.

Older notes elsewhere mention `LlmClient`, `EmergentAuth` or `StripePlaybook`. Those names do not
exist in the package; do not write shims for them.

## Emergent-managed Google sign-in

Recognise it by these pieces (documented at help.emergent.sh, "Emergent auth"):

- Frontend sends the user to `https://auth.emergentagent.com/?redirect=<app URL>` and reads
  `#session_id=...` from the URL fragment on return.
- Backend calls `GET https://demobackend.emergentagent.com/auth/v1/env/oauth/session-data` with
  header `X-Session-ID`, receives `id, email, name, picture, session_token`.
- Backend stores sessions in `db.user_sessions`, users in `db.users`, and sets an httpOnly
  `session_token` cookie (secure, `samesite=none`, 7 days). Protected routes read the cookie or an
  `Authorization: Bearer` header.

It depends on Emergent's servers; off-platform behaviour is not documented. Replace it with your
own Google OAuth client that keeps the same collections and cookie (replacement-registry.md).

## Routing convention: keep it

Every backend route is under `/api`. Emergent's ingress sends `/api/*` to the backend on 8001 or
8000 and everything else to the frontend. Keep the prefix; the Caddy rule then stays one line.

The frontend usually builds URLs as `` `${process.env.REACT_APP_BACKEND_URL}/api/...` ``. So the
self-hosted value is an **empty string** (same origin), not `/api`, which would produce `/api/api`.
An unset variable is worse: CRA inlines `undefined`, giving `undefined/api/...`.

## What is usually missing

Dockerfiles, compose, a reverse proxy config, `.env.example`, a health route, CI, tests that run
offline, `.gitignore` entries for `.env`, and pins that match the Python version you deploy on.

## What to keep

Route logic, Pydantic models, Mongo document shapes (they drive the seed data), the React app,
`memory/PRD.md`.
