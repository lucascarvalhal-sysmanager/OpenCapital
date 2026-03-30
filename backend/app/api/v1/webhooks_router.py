from __future__ import annotations

import stripe
from fastapi import APIRouter, Request

from app.core.config import get_settings
from app.core.exceptions import AppException
from app.core.response import success_response
from app.services.pagarme_service import PagarmePaymentService
from app.services.stripe_service import StripePaymentService

router = APIRouter(prefix="/api/v1/webhooks", tags=["webhooks"])
settings = get_settings()


# ── Pagar.me webhook (active gateway) ──


@router.post("/pagarme")
async def pagarme_webhook(request: Request):
    request_id = getattr(request.state, "request_id", None)
    raw_body = await request.body()
    signature = request.headers.get("x-hub-signature", "")

    is_valid = PagarmePaymentService.verify_webhook_signature(
        raw_body, signature, settings.pagarme_api_key or "",
    )
    if signature and not is_valid:
        raise AppException(code="UNAUTHORIZED", detail="Invalid webhook signature", status_code=401)

    service = PagarmePaymentService()
    result = service.process_webhook_event(raw_body, signature=signature, request_id=request_id or "")
    return success_response(result, request_id=request_id)


# ── Stripe webhook (dead code — kept for future use) ──


def get_stripe_service() -> StripePaymentService:
    return StripePaymentService()


@router.post("/stripe")
async def stripe_webhook(request: Request):
    """Dead code — Stripe webhook kept for future use. Active gateway is Pagar.me."""
    request_id = getattr(request.state, "request_id", None)
    raw_body = await request.body()
    signature = request.headers.get("Stripe-Signature")

    if not signature:
        raise AppException(code="UNAUTHORIZED", detail="Missing Stripe-Signature header", status_code=401)

    try:
        event = stripe.Webhook.construct_event(raw_body, signature, settings.stripe_webhook_secret)
    except stripe.error.SignatureVerificationError:
        raise AppException(code="UNAUTHORIZED", detail="Invalid webhook signature", status_code=401) from None

    result = get_stripe_service().process_webhook_event(event, request_id=request_id or event.id)
    return success_response(result, request_id=request_id)
