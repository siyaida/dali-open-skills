"""Own Google sign-in replacing Emergent-managed auth (template for backend/selfhost/google_auth.py).

Emergent's flow sends users to auth.emergentagent.com and exchanges a session_id with Emergent's
backend. This module talks to Google directly (Authlib + OpenID Connect) and keeps what the rest of
the app relies on: the `users` and `user_sessions` collections and the httpOnly `session_token`
cookie. The stub builder must match field names to the app's existing code before use.

Wire it in server.py (one call, after the app and db exist):

    from selfhost.google_auth import install_google_auth
    install_google_auth(app, db)

Frontend: the login button goes to `/api/auth/google/login`; remove the `#session_id` handling.

Env: GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, SESSION_SECRET (random, 32+ bytes), PUBLIC_BASE_URL
(e.g. https://app.fieldnote.example), optional AUTH_SUCCESS_PATH (default "/"),
SESSION_COOKIE_SECURE ("true" in production), SESSION_DAYS (default 7).
In Google Cloud Console add the redirect URI: <PUBLIC_BASE_URL>/api/auth/google/callback

Requirements (checked 2026-12-07): authlib==1.9.11, httpx2==2.18.0, itsdangerous==2.2.0.
"""
from __future__ import annotations

import os
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from authlib.integrations.starlette_client import OAuth, OAuthError
from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from starlette.middleware.sessions import SessionMiddleware

COOKIE = "session_token"


def _env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"{name} must be set for Google sign-in")
    return value


def install_google_auth(app: FastAPI, db) -> None:
    base = _env("PUBLIC_BASE_URL").rstrip("/")
    secure = os.getenv("SESSION_COOKIE_SECURE", "true").lower() == "true"
    days = int(os.getenv("SESSION_DAYS", "7"))
    success = os.getenv("AUTH_SUCCESS_PATH", "/")

    # Short-lived session cookie that only holds the OAuth state between login and callback.
    app.add_middleware(SessionMiddleware, secret_key=_env("SESSION_SECRET"), same_site="lax", https_only=secure)

    oauth = OAuth()
    oauth.register(
        name="google",
        client_id=_env("GOOGLE_CLIENT_ID"),
        client_secret=_env("GOOGLE_CLIENT_SECRET"),
        server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
        client_kwargs={"scope": "openid email profile"},
    )
    router = APIRouter(prefix="/api/auth")

    @router.get("/google/login")
    async def google_login(request: Request):
        return await oauth.google.authorize_redirect(request, f"{base}/api/auth/google/callback")

    @router.get("/google/callback")
    async def google_callback(request: Request):
        try:
            token = await oauth.google.authorize_access_token(request)
        except OAuthError as exc:
            raise HTTPException(status_code=401, detail="Google sign-in failed") from exc
        info = token.get("userinfo") or {}
        if not info.get("email") or not info.get("email_verified", False):
            raise HTTPException(status_code=401, detail="Google account email is not verified")

        now = datetime.now(timezone.utc)
        user = await db.users.find_one({"email": info["email"]}, {"_id": 0})
        if user is None:
            user = {"id": str(uuid.uuid4()), "email": info["email"], "name": info.get("name", ""),
                    "picture": info.get("picture", ""), "created_at": now.isoformat()}
            await db.users.insert_one(dict(user))
        session_token = secrets.token_urlsafe(32)
        await db.user_sessions.insert_one({
            "user_id": user["id"], "session_token": session_token,
            "expires_at": (now + timedelta(days=days)).isoformat(), "created_at": now.isoformat(),
        })
        resp = RedirectResponse(url=f"{base}{success}", status_code=302)
        resp.set_cookie(COOKIE, session_token, httponly=True, secure=secure, samesite="lax",
                        max_age=days * 86400, path="/")
        return resp

    @router.post("/logout")
    async def logout(request: Request):
        token = request.cookies.get(COOKIE)
        if token:
            await db.user_sessions.delete_one({"session_token": token})
        resp = RedirectResponse(url=f"{base}/", status_code=303)
        resp.delete_cookie(COOKIE, path="/")
        return resp

    app.include_router(router)
