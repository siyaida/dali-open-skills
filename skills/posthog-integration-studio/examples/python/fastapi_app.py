"""FastAPI wiring for PostHog (Fieldnote example). Checked against posthog 8.13 and fastapi 0.165.

- PosthogASGIMiddleware opens a context per request, reads X-POSTHOG-DISTINCT-ID /
  X-POSTHOG-SESSION-ID and captures unhandled exceptions (G23, G28).
- The auth dependency overwrites the context with the verified user and tenant (G24, G25).
- CORS allows the tracing headers (G19).
"""
from __future__ import annotations

import os
from contextlib import asynccontextmanager

import jwt  # PyJWT
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer
from posthog import identify_context, tag
from posthog.integrations.asgi import PosthogASGIMiddleware

from .posthog_client import capture, get_posthog

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/token")
JWT_SECRET = os.environ.get("JWT_SECRET", "")
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "https://app.fieldnote.example").split(",") if o.strip()]


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    ph = get_posthog()
    if ph is not None:
        ph.shutdown()


app = FastAPI(lifespan=lifespan)

ph = get_posthog()
if ph is not None:
    app.add_middleware(
        PosthogASGIMiddleware,
        client=ph,
        request_filter=lambda scope: scope.get("path") not in ("/healthz", "/readyz"),
    )

# Added last, so it runs first and answers preflights before anything else.
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,  # explicit list when credentials are on
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["authorization", "content-type",
                   "x-posthog-session-id", "x-posthog-distinct-id", "x-posthog-window-id"],
)


def distinct_id_from_claims(claims: dict) -> str | None:
    uid = claims.get("user_id")  # immutable ID claim added at token issue (G25)
    return str(uid) if uid is not None else claims.get("sub")


async def current_user(token: str = Depends(oauth2_scheme)) -> dict:
    try:
        claims = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=401, detail="invalid token") from exc
    user_id = distinct_id_from_claims(claims)
    if not user_id:
        raise HTTPException(status_code=401, detail="token has no subject")
    tenant_id = claims.get("tenant_id")
    identify_context(user_id)  # the verified user wins over the client header (G24)
    if tenant_id:
        tag("$groups", {"company": str(tenant_id)})
    return {"id": user_id, "company_id": tenant_id}


@app.post("/api/tenders/{tender_id}/submit")
async def submit_tender(tender_id: str, user: dict = Depends(current_user)):
    # ... business logic ...
    capture("tender submitted", properties={"tender_id": tender_id},
            groups={"company": str(user["company_id"])} if user["company_id"] else None)
    return {"ok": True}


@app.get("/healthz")
async def healthz():
    return {"ok": True}
