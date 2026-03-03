from datetime import datetime, timezone
import base64
import hashlib
import json
import secrets

import structlog
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from email_validator import EmailNotValidError, validate_email
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.core.config import settings
from app.core.metrics import inc_metric
from app.core.webhook_utils import canonical_payload
from app.models.user import User
from app.models.webhook_event import WebhookEvent
from app.services.email_service import EmailDeliveryError, send_credentials_email

logger = structlog.get_logger()


class PayloadValidationError(Exception):
    """Erro permanente de payload."""


class TransientProcessingError(Exception):
    """Erro transitório; webhook deve ser reprocessado."""


def _extract_event_type(payload: dict) -> str:
    event_type = payload.get("event")
    if not isinstance(event_type, str) or not event_type:
        raise PayloadValidationError("Missing or invalid event type")
    return event_type


def _extract_buyer(payload: dict) -> tuple[str, str]:
    data = payload.get("data", {})
    buyer = data.get("buyer", {}) if isinstance(data, dict) else {}

    email = buyer.get("email")
    full_name = buyer.get("name") or "Trader"
    if not isinstance(email, str) or not email:
        raise PayloadValidationError("Missing buyer email")
    try:
        normalized = validate_email(email.strip(), check_deliverability=False).normalized
    except EmailNotValidError as exc:
        raise PayloadValidationError("Invalid buyer email format") from exc
    if not isinstance(full_name, str):
        full_name = "Trader"
    full_name = full_name.strip() or "Trader"
    return normalized.lower(), full_name


def _build_event_id(payload: dict, canonical: str) -> str:
    candidate = payload.get("id") or payload.get("event_id")
    if isinstance(candidate, str) and candidate:
        return candidate
    return hashlib.sha256(canonical.encode()).hexdigest()


def _generate_temporary_password() -> str:
    # 24+ chars efetivos na prática, com fonte criptográfica.
    return secrets.token_urlsafe(18)


def _hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    iterations = 210_000
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        iterations,
    ).hex()
    return f"pbkdf2_sha256${iterations}${salt}${digest}"


def _encrypt_financial_data(payload: dict) -> str | None:
    payload_data = payload.get("data")
    if not isinstance(payload_data, dict):
        return None

    financial_payload = json.dumps(payload_data, separators=(",", ":"), sort_keys=True).encode()
    key = base64.b64decode(settings.hotmart_data_encryption_key)
    aesgcm = AESGCM(key)
    nonce = secrets.token_bytes(12)
    ciphertext = aesgcm.encrypt(nonce, financial_payload, None)
    return base64.b64encode(nonce + ciphertext).decode()


def process_hotmart_purchase_approved(
    session: Session,
    payload: dict,
    request_id: str,
) -> dict:
    started_at = datetime.now(timezone.utc)
    canonical = canonical_payload(payload)
    payload_hash = hashlib.sha256(canonical.encode()).hexdigest()
    event_type = _extract_event_type(payload)
    if event_type != "purchase.approved":
        raise PayloadValidationError("Unsupported event type")

    event_id = _build_event_id(payload, canonical)
    existing_event = session.exec(
        select(WebhookEvent).where(
            WebhookEvent.provider == "hotmart",
            WebhookEvent.event_id == event_id,
        )
    ).first()
    if existing_event:
        if not existing_event.email_sent:
            email, full_name = _extract_buyer(payload)
            user = session.exec(select(User).where(User.email == email)).first()
            if user is not None:
                temporary_password = _generate_temporary_password()
                user.password_hash = _hash_password(temporary_password)
                try:
                    send_credentials_email(email, full_name, temporary_password)
                    existing_event.email_sent = True
                    session.commit()
                    inc_metric("hotmart_webhook_email_retry_sent")
                    logger.info(
                        "webhook_duplicate_email_retried",
                        request_id=request_id,
                        event_id=event_id,
                    )
                    return {"status": "accepted", "event_id": event_id}
                except EmailDeliveryError as exc:
                    session.rollback()
                    inc_metric("hotmart_webhook_email_retryable_error")
                    raise TransientProcessingError("Email delivery failed on retry") from exc
        logger.info(
            "webhook_duplicate_ignored",
            request_id=request_id,
            provider="hotmart",
            event_id=event_id,
        )
        return {"status": "duplicate", "event_id": event_id}

    email, full_name = _extract_buyer(payload)
    user = session.exec(select(User).where(User.email == email)).first()

    temporary_password: str | None = None
    if user is None:
        temporary_password = _generate_temporary_password()
        password_hash = _hash_password(temporary_password)
        user = User(
            email=email,
            full_name=full_name,
            role="trader",
            password_hash=password_hash,
            is_active=True,
        )
        session.add(user)
    else:
        user.full_name = full_name or user.full_name
        user.role = "trader"
        user.is_active = True
        user.updated_at = datetime.now(timezone.utc)

    event = WebhookEvent(
        provider="hotmart",
        event_id=event_id,
        event_type=event_type,
        payload_hash=payload_hash,
        encrypted_financial_data=_encrypt_financial_data(payload),
    )
    session.add(event)

    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        logger.info(
            "webhook_duplicate_race_resolved",
            request_id=request_id,
            provider="hotmart",
            event_id=event_id,
        )
        inc_metric("hotmart_webhook_duplicate")
        return {"status": "duplicate", "event_id": event_id}
    except Exception:
        session.rollback()
        logger.exception(
            "webhook_processing_failed",
            request_id=request_id,
            event_id=event_id,
        )
        raise

    try:
        if temporary_password is not None:
            send_credentials_email(email, full_name, temporary_password)
            event.email_sent = True
            session.commit()
            inc_metric("hotmart_webhook_email_sent")
        else:
            inc_metric("hotmart_webhook_existing_user")
    except EmailDeliveryError as exc:
        session.rollback()
        logger.warning(
            "webhook_email_delivery_retryable_error",
            request_id=request_id,
            event_id=event_id,
            error=str(exc),
        )
        inc_metric("hotmart_webhook_email_retryable_error")
        raise TransientProcessingError("Email delivery failed") from exc
    except Exception:
        session.rollback()
        logger.exception(
            "webhook_email_failed",
            request_id=request_id,
            event_id=event_id,
        )
        inc_metric("hotmart_webhook_email_error")
        raise

    duration_ms = (datetime.now(timezone.utc) - started_at).total_seconds() * 1000
    inc_metric("hotmart_webhook_processed")
    logger.info(
        "webhook_processed",
        request_id=request_id,
        provider="hotmart",
        event_id=event_id,
        status="accepted",
        duration_ms=round(duration_ms, 2),
    )

    return {"status": "accepted", "event_id": event_id}
