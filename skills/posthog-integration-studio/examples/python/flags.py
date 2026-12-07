"""Feature flag helper that never forgets the tenant (Fieldnote example). Checked against posthog 8.13.

evaluate_flags() makes one /flags request (or none with local evaluation) and returns a snapshot.
Branch on the snapshot and pass it to capture(flags=...) so events carry the values the code used
(G33, G34). Kill switches default to the safe path when PostHog is unreachable.
"""
from __future__ import annotations

import logging

from .posthog_client import get_posthog

logger = logging.getLogger(__name__)


class _NoFlags:
    """Stand-in when analytics is off: every flag is off, every variant is None (control)."""

    def is_enabled(self, key: str, default_value: bool = False, **_: object) -> bool:
        return default_value

    def get_flag(self, key: str, default_value=None, **_: object):
        return default_value

    def get_flag_payload(self, key: str):
        return None

    def only_accessed(self):
        return None


def flags_for(user_id: str, company_id: str | None, *, flag_keys: list[str] | None = None):
    ph = get_posthog()
    if ph is None:
        return _NoFlags()
    try:
        return ph.evaluate_flags(
            user_id,
            groups={"company": company_id} if company_id else None,  # group-targeted flags need this (G33)
            flag_keys=flag_keys,
        )
    except Exception as exc:  # flags must not break the request; log so it is noticed
        logger.warning("flag evaluation failed for %s: %s", user_id, exc)
        return _NoFlags()


# Usage inside a request handler:
#
#   flags = flags_for(user.id, user.company_id)
#   if flags.is_enabled("tender-autofill-v2"):
#       result = autofill_v2(tender)
#   else:
#       result = autofill_v1(tender)
#   capture("tender autofilled", properties={"tender_id": tender.id},
#           groups={"company": user.company_id}, flags=flags.only_accessed())
#
#   variant = flags.get_flag("pricing-page-test")
#   if variant in (None, "control"):      # None while an experiment is still a draft (G35)
#       ...
#
#   if flags.is_enabled("kill-ai-drafting"):   # kill switch: missing flag means "keep running"
#       raise ServiceUnavailable()
