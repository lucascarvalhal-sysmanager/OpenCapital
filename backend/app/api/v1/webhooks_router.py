from __future__ import annotations

import stripe
from fastapi import APIRouter, Request

from app.core.config import get_settings
from app.core.exceptions import AppException
from app.core.response import success_response
from app.services.stripe_service import StripePaymentService

router = APIRouter(prefix="/api/v1/webhooks", tags=["webhooks"])
settings = get_settings()


def get_stripe_service() -> StripePaymentService:
    return StripePaymentService()


@router.post("/stripe")
async def stripe_webhook(request: Request):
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
