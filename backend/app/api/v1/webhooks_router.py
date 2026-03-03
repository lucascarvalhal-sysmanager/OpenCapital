import hashlib
import hmac

import structlog
from fastapi import APIRouter, Depends, Request
from sqlmodel import Session

from app.api.v1.deps import get_request_id
from app.core.config import settings
from app.core.database import get_session
from app.core.exceptions import AppException
from app.core.metrics import get_metrics_snapshot
from app.core.response import success_response
from app.core.webhook_utils import canonical_payload
from app.services.auth_service import (
    PayloadValidationError,
    TransientProcessingError,
    process_hotmart_purchase_approved,
    process_hotmart_subscription_revoked,
)

logger = structlog.get_logger()
router = APIRouter()


def _is_signature_valid(payload: dict, provided_signature: str) -> bool:
    expected = hmac.new(
        settings.hotmart_webhook_secret.encode(),
        canonical_payload(payload).encode(),
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, provided_signature)


@router.post("/webhooks/hotmart")
async def hotmart_webhook(
    request: Request,
    request_id: str = Depends(get_request_id),
    session: Session = Depends(get_session),
):
    try:
        payload = await request.json()
    except Exception as exc:
        raise AppException(
            code="WEBHOOK_INVALID_PAYLOAD",
            detail="Invalid JSON payload",
            status_code=400,
        ) from exc

    signature_header = settings.hotmart_signature_header
    signature = request.headers.get(signature_header) or request.headers.get(
        "x-hotmart-hottok"
    )
    if not signature or not _is_signature_valid(payload, signature):
        raise AppException(
            code="WEBHOOK_UNAUTHORIZED",
            detail="Webhook signature validation failed",
            status_code=401,
        )

    try:
        event_type = payload.get("event")
        if event_type == "purchase.approved":
            result = process_hotmart_purchase_approved(
                session=session,
                payload=payload,
                request_id=request_id,
            )
        elif event_type in {"purchase.canceled", "subscription.expired"}:
            result = process_hotmart_subscription_revoked(
                session=session,
                payload=payload,
                request_id=request_id,
            )
        else:
            raise PayloadValidationError("Unsupported event type")
    except PayloadValidationError as exc:
        raise AppException(
            code="WEBHOOK_INVALID_PAYLOAD",
            detail=str(exc),
            status_code=400,
        ) from exc
    except TransientProcessingError as exc:
        raise AppException(
            code="WEBHOOK_RETRYABLE_ERROR",
            detail=str(exc),
            status_code=503,
        ) from exc

    logger.info("webhook_hotmart_accepted", request_id=request_id, **result)
    return success_response(data=result, request_id=request_id)


@router.get("/webhooks/hotmart/metrics")
async def hotmart_webhook_metrics(request_id: str = Depends(get_request_id)):
    if not settings.debug:
        raise AppException(
            code="FORBIDDEN",
            detail="Metrics endpoint available only in debug mode",
            status_code=403,
        )
    return success_response(data=get_metrics_snapshot(), request_id=request_id)
