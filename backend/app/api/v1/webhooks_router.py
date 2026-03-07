from __future__ import annotations

import hashlib
import hmac
import json

from fastapi import APIRouter, Request
from pydantic import ValidationError

from app.core.config import get_settings
from app.core.exceptions import AppException
from app.core.response import success_response
from app.schemas.webhook import HotmartWebhookEvent
from app.services.auth_service import HotmartWebhookService

router = APIRouter(prefix="/api/v1/webhooks", tags=["webhooks"])
settings = get_settings()


def get_hotmart_service() -> HotmartWebhookService:
    return HotmartWebhookService()


def _extract_signature(request: Request) -> str | None:
    return (
        request.headers.get("X-Hotmart-Hmac-SHA256")
        or request.headers.get("X-Hotmart-Signature")
        or request.headers.get("X-Hub-Signature-256")
    )


def _extract_hottok(request: Request) -> str | None:
    return request.headers.get("X-Hotmart-Hottok")


def _normalize_signature(signature: str) -> str:
    normalized = signature.strip()
    if "=" in normalized:
        _, normalized = normalized.split("=", 1)
    return normalized


def _is_valid_hmac(raw_body: bytes, provided_signature: str | None) -> bool:
    if not settings.hotmart_webhook_secret or not provided_signature:
        return False

    digest = hmac.new(
        settings.hotmart_webhook_secret.encode("utf-8"),
        raw_body,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(digest, _normalize_signature(provided_signature))


def _is_valid_hottok(provided_hottok: str | None) -> bool:
    secret = settings.hotmart_hottok_secret or settings.hotmart_webhook_secret
    if not secret or not provided_hottok:
        return False
    return hmac.compare_digest(secret.strip(), provided_hottok.strip())


@router.post("/hotmart")
async def hotmart_webhook(request: Request):
    request_id = getattr(request.state, "request_id", None)
    raw_body = await request.body()
    signature = _extract_signature(request)
    hottok = _extract_hottok(request)

    is_valid = _is_valid_hmac(raw_body, signature) or _is_valid_hottok(hottok)
    if not is_valid:
        raise AppException(
            code="UNAUTHORIZED",
            detail="Invalid webhook signature",
            status_code=401,
        )

    try:
        payload = json.loads(raw_body)
    except json.JSONDecodeError as exc:
        raise AppException(
            code="INVALID_PAYLOAD",
            detail="Invalid JSON payload",
            status_code=400,
        ) from exc

    try:
        event = HotmartWebhookEvent.model_validate(payload)
    except ValidationError as exc:
        raise AppException(
            code="INVALID_PAYLOAD",
            detail="Missing or invalid required webhook fields",
            status_code=400,
        ) from exc

    try:
        result = get_hotmart_service().process_hotmart_event(event, request_id=request_id or event.request_id)
    except ValueError as exc:
        raise AppException(code="INVALID_PAYLOAD", detail=str(exc), status_code=400) from exc

    return success_response(result, request_id=request_id)
