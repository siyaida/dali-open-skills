"""Celery boundary for PostHog (Fieldnote example). Checked against posthog 8.13.

Import this module in BOTH the web process (producer) and every worker. The integration carries
distinct ID, session ID and context tags from the request that enqueued the task into the worker,
captures task failures, and emits task lifecycle events (G29, G30).
"""
from __future__ import annotations

import os

from celery import Celery
from posthog.integrations.celery import PosthogCeleryIntegration

from .posthog_client import capture, get_posthog

celery_app = Celery("fieldnote", broker=os.environ.get("CELERY_BROKER_URL", "redis://localhost:6379/0"))

_ph = get_posthog()
if _ph is not None:
    PosthogCeleryIntegration(
        client=_ph,
        capture_exceptions=True,
        capture_task_lifecycle_events=True,  # set False if the event volume is not worth it
        propagate_context=True,
        # (task_name, task_properties) -> bool; task_name can be None
        task_filter=lambda task_name, _props: not (task_name or "").startswith("celery."),
    ).instrument()


@celery_app.task(bind=True, max_retries=3)
def build_tender_pack(self, tender_id: str, requested_by: str | None, company_id: str | None):
    # Context from the producer is restored here. For beat jobs there is none, so pass the
    # user explicitly and never invent a placeholder distinct ID (G15).
    # ... work ...
    capture("tender pack built", distinct_id=requested_by,
            properties={"tender_id": tender_id},
            groups={"company": company_id} if company_id else None)
