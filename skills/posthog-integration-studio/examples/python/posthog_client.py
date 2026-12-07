"""One PostHog client per process (Fieldnote example).

Checked against posthog 8.13 (Python). Import `get_posthog()` everywhere; never construct a second
client. Env vars:
    POSTHOG_PROJECT_TOKEN   phc_ project token (required to enable analytics)
    POSTHOG_HOST            https://eu.i.posthog.com or https://us.i.posthog.com (match the region, G08)
    POSTHOG_SECRET_KEY      optional phs_/phx_ key for local flag evaluation (server only, G36)
    POSTHOG_AI_PRIVACY      "1" (default) sends AI metadata only; "0" sends prompts and outputs (G41)
    APP_ENV                 "test" disables sending
"""
from __future__ import annotations

import atexit
import logging
import os
from functools import lru_cache

from posthog import Posthog

logger = logging.getLogger(__name__)


def build_posthog() -> Posthog | None:
    token = os.getenv("POSTHOG_PROJECT_TOKEN")
    if not token:
        logger.info("POSTHOG_PROJECT_TOKEN not set; analytics disabled")
        return None
    host = os.getenv("POSTHOG_HOST")
    if not host:
        # The SDK would silently default to the US region (G08). Fail loudly instead.
        raise RuntimeError("POSTHOG_HOST must be set when POSTHOG_PROJECT_TOKEN is set")
    if not token.startswith("phc_"):
        raise RuntimeError("POSTHOG_PROJECT_TOKEN must be a phc_ project token (G13)")

    client = Posthog(
        token,  # positional: project_api_key. `api_key=` raises TypeError on 8.x (G26)
        host=host,
        secret_key=os.getenv("POSTHOG_SECRET_KEY") or None,
        enable_exception_autocapture=True,  # opt-in (G11)
        privacy_mode=os.getenv("POSTHOG_AI_PRIVACY", "1") == "1",
        disabled=os.getenv("APP_ENV") == "test",
    )
    atexit.register(client.shutdown)  # flush queued events on exit
    return client


@lru_cache(maxsize=1)
def get_posthog() -> Posthog | None:
    return build_posthog()


def capture(event: str, *, distinct_id: str | None = None, properties: dict | None = None,
            groups: dict | None = None, **kwargs) -> None:
    """Capture without letting analytics break the request. Logs instead of swallowing."""
    ph = get_posthog()
    if ph is None:
        return
    try:
        ph.capture(event, distinct_id=distinct_id, properties=properties, groups=groups, **kwargs)
    except Exception as exc:  # analytics must not take the app down, but failures stay visible
        logger.warning("posthog capture failed for %s: %s", event, exc)
