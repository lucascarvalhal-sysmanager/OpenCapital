from __future__ import annotations

import structlog
from fastapi import APIRouter

from app.core.exceptions import AppException
from app.core.response import success_response
from app.schemas.checkout import (
    CheckoutEmailCheck,
    CheckoutLoginRequest,
    CheckoutUserRegistration,
    CheckoutUserUpdate,
    CreateOrderRequest,
)
from app.schemas.verification_code import ResendCodeRequest, VerifyCodeRequest
from app.services.payment_factory import get_payment_service
from app.services.payment_provider import PaymentProvider
from app.services.verification_code_service import VerificationCodeService

logger = structlog.get_logger("checkout_router")

router = APIRouter(prefix="/api/v1/checkout", tags=["checkout"])


def _get_service() -> PaymentProvider:
    return get_payment_service()


@router.post("/register")
async def register_user(data: CheckoutUserRegistration):
    try:
        result = _get_service().register_user(data)
    except Exception as exc:
        if "email already exists" in str(exc).lower() or "email-already-exists" in str(exc).lower():
            raise AppException(code="CONFLICT", detail="Email already registered", status_code=409) from None
        raise
    return success_response(result)


@router.post("/check-email")
async def check_email(data: CheckoutEmailCheck):
    """Check if email is already registered. Returns {exists, uid?}."""
    try:
        from firebase_admin import auth
        user = auth.get_user_by_email(data.email)
        return success_response({"exists": True, "uid": user.uid})
    except Exception:
        return success_response({"exists": False})


def _mask_email(email: str) -> str:
    if not email or "@" not in email:
        return "***"
    local, domain = email.split("@", 1)
    if len(local) <= 2:
        masked = local[0] + "***"
    else:
        masked = local[0] + "***" + local[-1]
    return f"{masked}@{domain}"


@router.post("/login")
async def login_user(data: CheckoutLoginRequest):
    """Validate email+password via Firebase Identity Toolkit (service account OAuth2), then trigger 2FA."""
    import json

    import httpx
    from google.auth.transport.requests import Request as GoogleAuthRequest
    from google.oauth2 import service_account

    from app.core.config import get_settings

    s = get_settings()
    if not s.firebase_credentials_json:
        raise AppException(code="CONFIG_ERROR", detail="Firebase credentials not configured", status_code=500)

    # Build OAuth2 token from service account
    creds_info = json.loads(s.firebase_credentials_json)
    credentials = service_account.Credentials.from_service_account_info(
        creds_info,
        scopes=["https://www.googleapis.com/auth/identitytoolkit"],
    )
    credentials.refresh(GoogleAuthRequest())

    # Identity Toolkit — verifyPassword with service account bearer token
    resp = httpx.post(
        "https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword",
        headers={"Authorization": f"Bearer {credentials.token}"},
        json={"email": data.email, "password": data.password, "returnSecureToken": False},
        timeout=10.0,
    )
    if resp.status_code != 200:
        error_msg = resp.json().get("error", {}).get("message", "")
        invalid = ("INVALID_PASSWORD", "EMAIL_NOT_FOUND", "INVALID_LOGIN_CREDENTIALS")
        if any(k in error_msg for k in invalid):
            raise AppException(code="UNAUTHORIZED", detail="Email ou senha incorretos.", status_code=401)
        raise AppException(code="UNAUTHORIZED", detail="Falha na autenticacao.", status_code=401)

    firebase_user = resp.json()
    uid = firebase_user.get("localId", "")

    # Trigger 2FA verification code
    verification_service = VerificationCodeService()
    code_id = verification_service.create_and_send_code(uid, data.email)

    return success_response({
        "requires_2fa": True,
        "code_id": code_id,
        "uid": uid,
        "masked_email": _mask_email(data.email),
    })


@router.post("/verify-code")
async def checkout_verify_code(body: VerifyCodeRequest):
    """Verify 2FA code for checkout login. Returns uid on success."""
    verification_service = VerificationCodeService()
    result = verification_service.verify_code(body.code_id, body.code)

    if result.get("verified"):
        # Fetch uid from the verification code document
        from firebase_admin import firestore

        from app.core.firebase import get_firebase_app
        get_firebase_app()
        db = firestore.client()
        doc = db.collection("login_verification_codes").document(body.code_id).get()
        uid = doc.to_dict().get("userId", "") if doc.exists else ""
        return success_response({"verified": True, "uid": uid})

    # exhausted case — new code was auto-sent
    return success_response(result)


@router.post("/resend-code")
async def checkout_resend_code(body: ResendCodeRequest):
    """Resend 2FA code for checkout login."""
    verification_service = VerificationCodeService()
    new_code_id = verification_service.resend_code(body.code_id, body.method, body.phone)
    return success_response({"code_sent": True, "code_id": new_code_id})


@router.get("/user-profile/{uid}")
async def get_user_profile(uid: str):
    """Fetch user profile for checkout. Returns Firestore data + Firebase Auth email."""
    from firebase_admin import auth, firestore

    from app.core.firebase import get_firebase_app
    get_firebase_app()

    # Get email from Firebase Auth (always available)
    try:
        firebase_user = auth.get_user(uid)
    except Exception as exc:
        raise AppException(code="NOT_FOUND", detail="Usuario nao encontrado", status_code=404) from exc

    db = firestore.client()
    doc = db.collection("users").document(uid).get()
    user_data = doc.to_dict() if doc.exists else {}
    address = user_data.get("address", {})

    profile = {
        "uid": uid,
        "email": firebase_user.email or user_data.get("email", ""),
        "name": user_data.get("user_name", firebase_user.display_name or ""),
        "cpf": user_data.get("cpf", ""),
        "phone": user_data.get("phone", ""),
        "birth_date": user_data.get("birth_date", ""),
        "cep": address.get("cep", ""),
        "street": address.get("street", ""),
        "number": address.get("number", ""),
        "complement": address.get("complement", ""),
        "neighborhood": address.get("neighborhood", ""),
        "city": address.get("city", ""),
        "state": address.get("state", ""),
    }

    # Check if profile is complete for payment
    required = ["email", "name", "cpf", "phone", "cep", "street", "number", "neighborhood", "city", "state"]
    profile["profile_complete"] = all(profile.get(f) for f in required)

    return success_response(profile)


@router.put("/update-profile")
async def update_user_profile(data: CheckoutUserUpdate):
    result = _get_service().update_user_profile(data.uid, data)
    return success_response(result)


@router.post("/create-order")
async def create_order(data: CreateOrderRequest):
    try:
        result = _get_service().create_order(
            user_uid=data.user_uid,
            product_slug=data.product_slug,
            payment_method=data.payment_method,
            installments=data.installments,
            card_hash=data.card_hash,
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
    result = _get_service().get_order(order_id)
    if not result:
        raise AppException(code="NOT_FOUND", detail="Order not found", status_code=404)
    return success_response(result)


@router.post("/simulate-payment/{order_id}")
async def simulate_payment(order_id: str):
    """DEV ONLY — Simulates order.paid webhook for local testing."""
    from app.core.config import get_settings
    s = get_settings()
    if s.app_env not in ("development", "dev", "local"):
        raise AppException(code="FORBIDDEN", detail="Only available in development", status_code=403)

    from firebase_admin import firestore

    from app.core.firebase import get_firebase_app

    get_firebase_app()
    db = firestore.client()

    doc = db.collection("orders").document(order_id).get()
    if not doc.exists:
        raise AppException(code="NOT_FOUND", detail="Order not found", status_code=404)

    order_data = doc.to_dict()
    pagarme_order_id = order_data.get("pagarme_order_id", "")
    user_uid = order_data.get("user_uid", "")

    # Build fake webhook event and process it
    fake_event = {
        "id": f"sim_{order_id}",
        "type": "order.paid",
        "data": {
            "id": pagarme_order_id,
            "amount": order_data.get("amount_cents"),
            "metadata": {
                "user_uid": user_uid,
                "product_slug": order_data.get("product_slug"),
                "internal_order_id": order_id,
            },
        },
    }

    service = _get_service()
    service._handle_order_paid(fake_event)
    service._mark_event_done(
        event_id=fake_event["id"],
        event_type="order.paid",
        request_id="simulate",
        status="processed",
    )

    return success_response({"order_id": order_id, "status": "paid", "simulated": True})
