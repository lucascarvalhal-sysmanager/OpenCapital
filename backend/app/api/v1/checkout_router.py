from __future__ import annotations

import structlog
from fastapi import APIRouter

from app.core.exceptions import AppException
from app.core.response import success_response
from app.schemas.checkout import (
    CheckoutLoginRequest,
    CheckoutUserRegistration,
    CheckoutUserUpdate,
    CreatePaymentIntentRequest,
)
from app.services.stripe_service import StripePaymentService

logger = structlog.get_logger("checkout_router")

router = APIRouter(prefix="/api/v1/checkout", tags=["checkout"])


def get_stripe_service() -> StripePaymentService:
    return StripePaymentService()


@router.post("/register")
async def register_user(data: CheckoutUserRegistration):
    try:
        result = get_stripe_service().register_user(data)
    except Exception as exc:
        if "email already exists" in str(exc).lower() or "email-already-exists" in str(exc).lower():
            raise AppException(code="CONFLICT", detail="Email already registered", status_code=409) from None
        raise
    return success_response(result)


@router.post("/login")
async def login_user(data: CheckoutLoginRequest):
    try:
        result = get_stripe_service().get_user_profile(data.email)
    except Exception as exc:
        if "not found" in str(exc).lower() or "user_not_found" in str(exc).lower():
            raise AppException(code="NOT_FOUND", detail="User not found", status_code=404) from None
        raise
    return success_response(result)


@router.put("/update-profile")
async def update_user_profile(data: CheckoutUserUpdate):
    result = get_stripe_service().update_user_profile(data.uid, data)
    return success_response(result)


@router.post("/create-payment-intent")
async def create_payment_intent(data: CreatePaymentIntentRequest):
    try:
        result = get_stripe_service().create_payment_intent(
            user_uid=data.user_uid,
            product_slug=data.product_slug,
            payment_method=data.payment_method,
            installments=data.installments,
            xpromo=data.xpromo,
        )
    except Exception as exc:
        detail = str(exc)
        if "invalid" in detail.lower() and "payment method" in detail.lower():
            raise AppException(
                code="PAYMENT_METHOD_UNAVAILABLE",
                detail=f"Forma de pagamento '{data.payment_method}' nao disponivel. Tente outra opcao.",
                status_code=422,
            ) from None
        raise
    return success_response(result)


@router.get("/order/{order_id}")
async def get_order(order_id: str):
    result = get_stripe_service().get_order(order_id)
    if not result:
        raise AppException(code="NOT_FOUND", detail="Order not found", status_code=404)
    return success_response(result)
