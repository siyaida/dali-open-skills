"""Traced Anthropic and OpenAI clients (Fieldnote example).

Checked against posthog 8.13: wrappers live in posthog.ai.anthropic and posthog.ai.openai (G27).
They subclass the vendor SDKs, so the rest of the code keeps calling messages.create /
chat.completions.create / responses.create as before. Model IDs come from settings, never from here.
"""
from __future__ import annotations

import logging
import os
import uuid
from functools import lru_cache

from .posthog_client import get_posthog

logger = logging.getLogger(__name__)

# Only ImportError falls back. Any other error must surface (G27).
try:
    from posthog.ai.anthropic import Anthropic as _Anthropic
    from posthog.ai.openai import OpenAI as _OpenAI
    TRACED = True
except ImportError:
    logger.warning("posthog.ai unavailable; LLM calls will not be traced")
    from anthropic import Anthropic as _Anthropic  # type: ignore[assignment]
    from openai import OpenAI as _OpenAI  # type: ignore[assignment]
    TRACED = False


def _kwargs() -> dict:
    ph = get_posthog()
    return {"posthog_client": ph} if (TRACED and ph is not None) else {}


@lru_cache(maxsize=1)
def anthropic_client():
    if TRACED and get_posthog() is None:
        # Wrappers need a client; without one, use the plain SDK class from the wrapper's parent.
        from anthropic import Anthropic
        return Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    return _Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"], **_kwargs())


@lru_cache(maxsize=1)
def openai_client():
    if TRACED and get_posthog() is None:
        from openai import OpenAI
        return OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    return _OpenAI(api_key=os.environ["OPENAI_API_KEY"], **_kwargs())


def new_trace_id(kind: str, object_id: str) -> str:
    """One trace per user action, shared by every model call that action makes."""
    return f"{kind}-{object_id}-{uuid.uuid4().hex[:12]}"


def posthog_call_kwargs(*, trace_id: str, operation: str, user_id: str | None = None,
                        company_id: str | None = None, private: bool = False, **props) -> dict:
    """Per-call PostHog arguments. Pass them only to wrapped clients."""
    if not TRACED or get_posthog() is None:
        return {}
    kw: dict = {
        "posthog_trace_id": trace_id,
        "posthog_properties": {"operation": operation, **props},
    }
    if user_id:  # optional inside a request context; required in workers (G30)
        kw["posthog_distinct_id"] = user_id
    if company_id:
        kw["posthog_groups"] = {"company": company_id}
    if private:  # per-call privacy can only turn privacy on (G41)
        kw["posthog_privacy_mode"] = True
    return kw


def draft_answer(question: str, *, tender_id: str, user_id: str, company_id: str) -> str:
    """Example call site: one tender question answered by the configured model."""
    trace_id = new_trace_id("tender", tender_id)
    msg = anthropic_client().messages.create(
        model=os.environ["ANTHROPIC_MODEL"],  # e.g. set in settings, not hard-coded
        max_tokens=2048,
        messages=[{"role": "user", "content": question}],
        **posthog_call_kwargs(trace_id=trace_id, operation="draft_answer", user_id=user_id,
                              company_id=company_id, tender_id=tender_id),
    )
    return "".join(block.text for block in msg.content if getattr(block, "type", "") == "text")
