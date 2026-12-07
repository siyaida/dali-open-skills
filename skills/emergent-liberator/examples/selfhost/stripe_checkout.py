"""Self-hosted stand-in for `emergentintegrations.payments.stripe.checkout` (template for
backend/selfhost/stripe_checkout.py), built on the official `stripe` SDK.

Keeps the names Emergent apps import: StripeCheckout, CheckoutSessionRequest,
CheckoutSessionResponse, CheckoutStatusResponse, WebhookEventResponse. The stub builder must
check field names against the app's call sites and the package source at the pinned version.

- Keys come from STRIPE_API_KEY (and STRIPE_WEBHOOK_SECRET). Emergent-proxied test keys
  (containing "sk_test_emergent") are refused with a clear error.
- Uses StripeClient.v1 (stripe-python 17.x; the non-v1 paths are deprecated). Sync calls run in a
  worker thread.
- Amounts are given in major units (10.5 = 10.50) as in Emergent apps and converted to minor units.
"""
from __future__ import annotations

import asyncio
import os
from typing import Any

import stripe
from pydantic import BaseModel

ZERO_DECIMAL = {"bif", "clp", "djf", "gnf", "jpy", "kmf", "krw", "mga", "pyg", "rwf", "ugx", "vnd", "vuv",
                "xaf", "xof", "xpf"}


class StripeConfigError(RuntimeError):
    pass


class CheckoutSessionRequest(BaseModel):
    amount: float | None = None
    currency: str = "usd"
    success_url: str
    cancel_url: str
    metadata: dict[str, str] | None = None
    stripe_price_id: str | None = None
    quantity: int = 1
    product_name: str = "Order"


class CheckoutSessionResponse(BaseModel):
    url: str
    session_id: str


class CheckoutStatusResponse(BaseModel):
    status: str
    payment_status: str
    amount_total: int | None
    currency: str | None
    metadata: dict[str, Any] = {}


class WebhookEventResponse(BaseModel):
    event_type: str
    event_id: str
    session_id: str | None = None
    payment_status: str | None = None
    metadata: dict[str, Any] = {}


def _minor_units(amount: float, currency: str) -> int:
    return int(round(amount)) if currency.lower() in ZERO_DECIMAL else int(round(amount * 100))


class StripeCheckout:
    def __init__(self, api_key: str | None = None, webhook_secret: str | None = None,
                 webhook_url: str | None = None) -> None:
        key = api_key or os.getenv("STRIPE_API_KEY")
        if not key:
            raise StripeConfigError("STRIPE_API_KEY is not set")
        if "sk_test_emergent" in key:
            raise StripeConfigError("this is an Emergent-proxied test key; create your own Stripe key")
        self._client = stripe.StripeClient(key)
        self._webhook_secret = webhook_secret or os.getenv("STRIPE_WEBHOOK_SECRET")
        self.webhook_url = webhook_url  # kept for signature compatibility; configure the endpoint in Stripe

    async def create_checkout_session(self, req: CheckoutSessionRequest) -> CheckoutSessionResponse:
        if req.stripe_price_id:
            line_items = [{"price": req.stripe_price_id, "quantity": req.quantity}]
        elif req.amount is not None:
            line_items = [{"quantity": req.quantity, "price_data": {
                "currency": req.currency.lower(),
                "unit_amount": _minor_units(req.amount, req.currency),
                "product_data": {"name": req.product_name},
            }}]
        else:
            raise ValueError("set amount or stripe_price_id")
        params = {"mode": "payment", "line_items": line_items, "success_url": req.success_url,
                  "cancel_url": req.cancel_url, "metadata": req.metadata or {}}
        session = await asyncio.to_thread(self._client.v1.checkout.sessions.create, params=params)
        return CheckoutSessionResponse(url=session.url, session_id=session.id)

    async def get_checkout_status(self, session_id: str) -> CheckoutStatusResponse:
        s = await asyncio.to_thread(self._client.v1.checkout.sessions.retrieve, session_id)
        return CheckoutStatusResponse(status=s.status, payment_status=s.payment_status,
                                      amount_total=s.amount_total, currency=s.currency,
                                      metadata=dict(s.metadata or {}))

    async def handle_webhook(self, webhook_body: bytes, signature: str | None) -> WebhookEventResponse:
        if not self._webhook_secret:
            raise StripeConfigError("STRIPE_WEBHOOK_SECRET is not set; unsigned webhooks are refused")
        event = stripe.Webhook.construct_event(webhook_body, signature or "", self._webhook_secret)
        obj = event["data"]["object"]
        return WebhookEventResponse(
            event_type=event["type"], event_id=event["id"],
            session_id=obj.get("id") if obj.get("object") == "checkout.session" else None,
            payment_status=obj.get("payment_status"), metadata=dict(obj.get("metadata") or {}),
        )
