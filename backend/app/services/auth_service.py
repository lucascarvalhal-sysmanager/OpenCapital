from datetime import datetime, timedelta, timezone
import base64
import hashlib
import json
from pathlib import Path
import secrets

import structlog
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from email_validator import EmailNotValidError, validate_email
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.core.config import settings
from app.core.metrics import inc_metric
from app.core.redis import get_redis
from app.core.security import (
    build_refresh_token,
    create_access_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.core.webhook_utils import canonical_payload
from app.models.refresh_token import RefreshToken
from app.models.lgpd_request import LgpdRequest
from app.models.terms_acceptance import TermsAcceptance
from app.models.user import User
from app.models.webhook_event import WebhookEvent
from app.services.email_service import EmailDeliveryError, send_credentials_email

logger = structlog.get_logger()
_PRIVACY_EXPORT_TTL_HOURS = 24
_PRIVACY_EXPORTS_DIR = Path("privacy_exports")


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


def _extract_email_for_revocation(payload: dict) -> str:
    data = payload.get("data", {})
    if not isinstance(data, dict):
        raise PayloadValidationError("Missing data payload")

    candidate_paths = (
        ("buyer", "email"),
        ("subscriber", "email"),
        ("user", "email"),
    )
    email: str | None = None
    for parent_key, child_key in candidate_paths:
        parent = data.get(parent_key)
        if isinstance(parent, dict):
            candidate = parent.get(child_key)
            if isinstance(candidate, str) and candidate.strip():
                email = candidate
                break

    if email is None:
        purchase = data.get("purchase")
        if isinstance(purchase, dict):
            buyer = purchase.get("buyer")
            if isinstance(buyer, dict):
                candidate = buyer.get("email")
                if isinstance(candidate, str) and candidate.strip():
                    email = candidate

    if email is None:
        raise PayloadValidationError("Missing buyer email")

    try:
        normalized = validate_email(email.strip(), check_deliverability=False).normalized
    except EmailNotValidError as exc:
        raise PayloadValidationError("Invalid buyer email format") from exc
    return normalized.lower()


def _build_event_id(payload: dict, canonical: str) -> str:
    candidate = payload.get("id") or payload.get("event_id")
    if isinstance(candidate, str) and candidate:
        return candidate
    return hashlib.sha256(canonical.encode()).hexdigest()


def _generate_temporary_password() -> str:
    # 24+ chars efetivos na prática, com fonte criptográfica.
    return secrets.token_urlsafe(18)


def _hash_password(password: str) -> str:
    return hash_password(password)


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


def process_hotmart_subscription_revoked(
    session: Session,
    payload: dict,
    request_id: str,
) -> dict:
    started_at = datetime.now(timezone.utc)
    canonical = canonical_payload(payload)
    payload_hash = hashlib.sha256(canonical.encode()).hexdigest()
    event_type = _extract_event_type(payload)
    if event_type not in {"purchase.canceled", "subscription.expired"}:
        raise PayloadValidationError("Unsupported event type")

    event_id = _build_event_id(payload, canonical)
    existing_event = session.exec(
        select(WebhookEvent).where(
            WebhookEvent.provider == "hotmart",
            WebhookEvent.event_id == event_id,
        )
    ).first()
    if existing_event:
        logger.info(
            "webhook_duplicate_ignored",
            request_id=request_id,
            provider="hotmart",
            event_id=event_id,
            event_type=event_type,
            status="duplicate",
            reason="duplicate_event",
        )
        return {"status": "duplicate", "event_id": event_id}

    email = _extract_email_for_revocation(payload)
    user = session.exec(select(User).where(User.email == email)).first()
    now = datetime.now(timezone.utc)
    revoked_tokens = 0

    if user is not None:
        if user.is_active:
            user.is_active = False
            user.updated_at = now
        user.auth_version += 1
        active_tokens = session.exec(
            select(RefreshToken).where(
                RefreshToken.user_id == user.id,
                RefreshToken.revoked_at.is_(None),
            )
        ).all()
        for token in active_tokens:
            token.revoked_at = now
        revoked_tokens = len(active_tokens)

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
            event_type=event_type,
            status="duplicate",
            reason="race_condition_duplicate",
        )
        return {"status": "duplicate", "event_id": event_id}
    except Exception:
        session.rollback()
        logger.exception(
            "webhook_processing_failed",
            request_id=request_id,
            event_id=event_id,
            event_type=event_type,
        )
        raise

    duration_ms = (datetime.now(timezone.utc) - started_at).total_seconds() * 1000
    logger.info(
        "webhook_access_revoked",
        request_id=request_id,
        provider="hotmart",
        event_id=event_id,
        event_type=event_type,
        email=email,
        user_id=user.id if user else None,
        user_found=user is not None,
        revoked_tokens=revoked_tokens,
        status="accepted",
        reason="subscription_revoked",
        duration_ms=round(duration_ms, 2),
    )
    inc_metric("hotmart_webhook_processed")
    return {
        "status": "accepted",
        "event_id": event_id,
        "access_revoked": user is not None,
    }


def _auth_rate_limit_key(email: str, ip_address: str) -> str:
    return f"auth:login:{email}:{ip_address}"


def is_auth_rate_limited(email: str, ip_address: str) -> bool:
    key = _auth_rate_limit_key(email=email, ip_address=ip_address)
    try:
        redis = get_redis()
        attempts = int(redis.incr(key))
        if attempts == 1:
            redis.expire(key, settings.auth_rate_limit_window_seconds)
        return attempts > settings.auth_rate_limit_attempts
    except Exception:
        return False


def _persist_refresh_token(session: Session, user_id: int, refresh_token: str) -> None:
    expires_at = datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days)
    session.add(
        RefreshToken(
            user_id=user_id,
            token_id_hash=hash_refresh_token(refresh_token),
            expires_at=expires_at,
        )
    )


def _is_terms_acceptance_required(session: Session, user_id: int) -> bool:
    acceptance = session.exec(
        select(TermsAcceptance).where(
            TermsAcceptance.user_id == user_id,
            TermsAcceptance.terms_version == settings.terms_version,
            TermsAcceptance.privacy_version == settings.privacy_policy_version,
            TermsAcceptance.accepted_terms.is_(True),
            TermsAcceptance.accepted_privacy.is_(True),
        )
    ).first()
    return acceptance is None


def is_terms_acceptance_required_for_user(session: Session, user: User) -> bool:
    return _is_terms_acceptance_required(session, user.id)


def is_assessment_required_for_user(user: User) -> bool:
    return user.assessment_level is None or user.assessment_completed_at is None


def _resolve_mode_preference(level: str) -> str:
    if level == "iniciante":
        return "autonomo"
    if level == "intermediario":
        return "guiado"
    return "escolha_livre"


def _resolve_education_content_level(level: str) -> str:
    return level


def _calculate_assessment_level(experience_years: int, market_knowledge: int, risk_tolerance: int) -> str:
    if experience_years <= 1 and market_knowledge <= 2 and risk_tolerance <= 2:
        return "iniciante"
    if experience_years >= 4 and market_knowledge >= 4 and risk_tolerance >= 4:
        return "avancado"
    return "intermediario"


def _get_user_from_refresh_token(session: Session, refresh_token: str, request_id: str) -> tuple[dict | None, User | None]:
    now = datetime.now(timezone.utc)
    token_hash = hash_refresh_token(refresh_token)
    token = session.exec(select(RefreshToken).where(RefreshToken.token_id_hash == token_hash)).first()
    if token is None:
        logger.warning("refresh_token_lookup_failed", request_id=request_id, reason="invalid_refresh_token")
        return {"error_code": "UNAUTHORIZED"}, None

    expires_at = token.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if token.revoked_at is not None or expires_at <= now:
        logger.warning("refresh_token_lookup_failed", request_id=request_id, reason="expired_or_revoked")
        return {"error_code": "UNAUTHORIZED"}, None

    user = session.exec(select(User).where(User.id == token.user_id)).first()
    if user is None:
        logger.warning("refresh_token_lookup_failed", request_id=request_id, reason="user_not_found")
        return {"error_code": "UNAUTHORIZED"}, None
    if not user.is_active:
        logger.warning("refresh_token_lookup_failed", request_id=request_id, reason="access_revoked")
        return {"error_code": "ACCESS_REVOKED"}, None

    return {"token": token}, user


def authenticate_user(
    session: Session,
    email: str,
    password: str,
    request_id: str,
    ip_address: str,
) -> dict:
    normalized_email = email.strip().lower()
    if is_auth_rate_limited(normalized_email, ip_address):
        logger.warning(
            "login_rate_limited",
            request_id=request_id,
            email=normalized_email,
            ip_address=ip_address,
        )
        return {"error_code": "RATE_LIMITED"}

    user = session.exec(select(User).where(User.email == normalized_email)).first()
    if user is None or not verify_password(password, user.password_hash):
        logger.warning(
            "login_failed",
            request_id=request_id,
            email=normalized_email,
            reason="invalid_credentials",
        )
        return {"error_code": "UNAUTHORIZED"}
    if not user.is_active:
        logger.warning(
            "login_failed",
            request_id=request_id,
            email=normalized_email,
            reason="inactive_user",
        )
        return {"error_code": "ACCESS_REVOKED"}

    access_token = create_access_token(
        subject=str(user.id),
        role=user.role,
        auth_version=user.auth_version,
    )
    refresh_token, _ = build_refresh_token()
    csrf_token = secrets.token_urlsafe(24)
    _persist_refresh_token(session, user.id, refresh_token)
    session.commit()
    logger.info("login_success", request_id=request_id, user_id=user.id, role=user.role)
    return {
        "user_id": user.id,
        "role": user.role,
        "requires_terms_acceptance": _is_terms_acceptance_required(session, user.id),
        "requires_assessment": is_assessment_required_for_user(user),
        "access_token": access_token,
        "refresh_token": refresh_token,
        "csrf_token": csrf_token,
    }


def rotate_refresh_token(session: Session, refresh_token: str, request_id: str) -> dict:
    lookup, user = _get_user_from_refresh_token(session, refresh_token, request_id)
    if user is None:
        return lookup or {"error_code": "UNAUTHORIZED"}

    now = datetime.now(timezone.utc)
    token = lookup["token"]
    token.revoked_at = now
    access_token = create_access_token(
        subject=str(user.id),
        role=user.role,
        auth_version=user.auth_version,
    )
    new_refresh_token, _ = build_refresh_token()
    csrf_token = secrets.token_urlsafe(24)
    _persist_refresh_token(session, user.id, new_refresh_token)
    session.commit()
    logger.info("refresh_success", request_id=request_id, user_id=user.id)
    return {
        "user_id": user.id,
        "role": user.role,
        "requires_terms_acceptance": _is_terms_acceptance_required(session, user.id),
        "requires_assessment": is_assessment_required_for_user(user),
        "access_token": access_token,
        "refresh_token": new_refresh_token,
        "csrf_token": csrf_token,
    }


def revoke_refresh_token(session: Session, refresh_token: str, request_id: str) -> bool:
    token_hash = hash_refresh_token(refresh_token)
    token = session.exec(select(RefreshToken).where(RefreshToken.token_id_hash == token_hash)).first()
    if token is None:
        logger.warning("logout_failed", request_id=request_id, reason="token_not_found")
        return False
    if token.revoked_at is None:
        token.revoked_at = datetime.now(timezone.utc)
        session.commit()
    logger.info("logout_success", request_id=request_id, user_id=token.user_id)
    return True


def get_session_status(session: Session, refresh_token: str, request_id: str) -> dict:
    lookup, user = _get_user_from_refresh_token(session, refresh_token, request_id)
    if user is None:
        return lookup or {"error_code": "UNAUTHORIZED"}

    return {
        "user_id": user.id,
        "role": user.role,
        "requires_terms_acceptance": _is_terms_acceptance_required(session, user.id),
        "requires_assessment": is_assessment_required_for_user(user),
    }


def accept_terms(
    session: Session,
    refresh_token: str,
    accepted_terms: bool,
    accepted_privacy: bool,
    request_id: str,
) -> dict:
    if not accepted_terms or not accepted_privacy:
        return {"error_code": "TERMS_VALIDATION_ERROR"}

    lookup, user = _get_user_from_refresh_token(session, refresh_token, request_id)
    if user is None:
        return lookup or {"error_code": "UNAUTHORIZED"}

    now = datetime.now(timezone.utc)
    existing_current = session.exec(
        select(TermsAcceptance).where(
            TermsAcceptance.user_id == user.id,
            TermsAcceptance.terms_version == settings.terms_version,
            TermsAcceptance.privacy_version == settings.privacy_policy_version,
            TermsAcceptance.accepted_terms.is_(True),
            TermsAcceptance.accepted_privacy.is_(True),
        )
    ).first()
    if existing_current is not None:
        return {"status": "duplicate", "requires_terms_acceptance": False}

    acceptance = TermsAcceptance(
        user_id=user.id,
        terms_version=settings.terms_version,
        privacy_version=settings.privacy_policy_version,
        accepted_terms=True,
        accepted_privacy=True,
        accepted_at=now,
        created_at=now,
        updated_at=now,
    )
    session.add(acceptance)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        # Another concurrent request already persisted same acceptance.
        existing_current = session.exec(
            select(TermsAcceptance).where(
                TermsAcceptance.user_id == user.id,
                TermsAcceptance.terms_version == settings.terms_version,
                TermsAcceptance.privacy_version == settings.privacy_policy_version,
                TermsAcceptance.accepted_terms.is_(True),
                TermsAcceptance.accepted_privacy.is_(True),
            )
        ).first()
        if existing_current is not None:
            return {"status": "duplicate", "requires_terms_acceptance": False}
        raise

    return {"status": "accepted", "requires_terms_acceptance": False}


def get_assessment_state(session: Session, refresh_token: str, request_id: str) -> dict:
    lookup, user = _get_user_from_refresh_token(session, refresh_token, request_id)
    if user is None:
        return lookup or {"error_code": "UNAUTHORIZED"}
    return {
        "level": user.assessment_level,
        "mode_preference": user.assessment_mode_preference,
        "education_content_level": (
            _resolve_education_content_level(user.assessment_level)
            if user.assessment_level is not None
            else None
        ),
        "completed_at": user.assessment_completed_at.isoformat() if user.assessment_completed_at else None,
        "requires_assessment": is_assessment_required_for_user(user),
    }


def submit_assessment(
    session: Session,
    refresh_token: str,
    experience_years: int,
    market_knowledge: int,
    risk_tolerance: int,
    request_id: str,
) -> dict:
    lookup, user = _get_user_from_refresh_token(session, refresh_token, request_id)
    if user is None:
        return lookup or {"error_code": "UNAUTHORIZED"}
    if _is_terms_acceptance_required(session, user.id):
        return {"error_code": "TERMS_ACCEPTANCE_REQUIRED"}

    if (
        experience_years < 0
        or experience_years > 50
        or market_knowledge < 1
        or market_knowledge > 5
        or risk_tolerance < 1
        or risk_tolerance > 5
    ):
        return {"error_code": "ASSESSMENT_INVALID_PAYLOAD"}

    level = _calculate_assessment_level(experience_years, market_knowledge, risk_tolerance)
    now = datetime.now(timezone.utc)
    answers = {
        "experience_years": experience_years,
        "market_knowledge": market_knowledge,
        "risk_tolerance": risk_tolerance,
    }
    user.assessment_level = level
    user.assessment_mode_preference = _resolve_mode_preference(level)
    user.assessment_answers_json = json.dumps(answers, separators=(",", ":"))
    user.assessment_completed_at = now
    user.updated_at = now
    session.commit()
    return {
        "level": level,
        "mode_preference": user.assessment_mode_preference,
        "education_content_level": _resolve_education_content_level(level),
        "requires_assessment": False,
    }


def _as_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _serialize_dt(value: datetime | None) -> str | None:
    normalized = _as_utc(value)
    return normalized.isoformat() if normalized is not None else None


def _privacy_request_to_dict(request: LgpdRequest) -> dict:
    now = datetime.now(timezone.utc)
    expires_at = _as_utc(request.expires_at)
    return {
        "id": request.id,
        "type": request.request_type,
        "status": request.status,
        "requested_at": _serialize_dt(request.requested_at),
        "processed_at": _serialize_dt(request.processed_at),
        "expires_at": _serialize_dt(request.expires_at),
        "download_available": (
            request.request_type == "export"
            and request.status == "completed"
            and request.artifact_path is not None
            and expires_at is not None
            and expires_at > now
        ),
    }


def get_privacy_status(session: Session, refresh_token: str, request_id: str) -> dict:
    lookup, user = _get_user_from_refresh_token(session, refresh_token, request_id)
    if user is None:
        return lookup or {"error_code": "UNAUTHORIZED"}

    requests = session.exec(
        select(LgpdRequest)
        .where(LgpdRequest.user_id == user.id)
        .order_by(LgpdRequest.requested_at.desc())
    ).all()
    return {
        "requests": [_privacy_request_to_dict(item) for item in requests],
    }


def _build_user_export_payload(session: Session, user: User) -> dict:
    terms = session.exec(
        select(TermsAcceptance).where(TermsAcceptance.user_id == user.id).order_by(TermsAcceptance.accepted_at.desc())
    ).all()
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "profile": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
            "is_active": user.is_active,
            "created_at": _serialize_dt(user.created_at),
            "updated_at": _serialize_dt(user.updated_at),
        },
        "assessment": {
            "level": user.assessment_level,
            "mode_preference": user.assessment_mode_preference,
            "answers_json": user.assessment_answers_json,
            "completed_at": _serialize_dt(user.assessment_completed_at),
        },
        "terms_acceptance": [
            {
                "terms_version": item.terms_version,
                "privacy_version": item.privacy_version,
                "accepted_terms": item.accepted_terms,
                "accepted_privacy": item.accepted_privacy,
                "accepted_at": _serialize_dt(item.accepted_at),
            }
            for item in terms
        ],
        "operations": [],
    }


def request_data_export(session: Session, refresh_token: str, request_id: str) -> dict:
    lookup, user = _get_user_from_refresh_token(session, refresh_token, request_id)
    if user is None:
        return lookup or {"error_code": "UNAUTHORIZED"}

    now = datetime.now(timezone.utc)
    active_request = session.exec(
        select(LgpdRequest).where(
            LgpdRequest.user_id == user.id,
            LgpdRequest.request_type == "export",
            LgpdRequest.status.in_(("requested", "processing")),
        )
    ).first()
    if active_request is not None:
        return {
            "request": _privacy_request_to_dict(active_request),
            "status": "duplicate",
        }

    request = LgpdRequest(
        user_id=user.id,
        request_type="export",
        status="processing",
        requested_at=now,
        updated_at=now,
    )
    session.add(request)
    session.flush()

    _PRIVACY_EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
    payload = _build_user_export_payload(session, user)
    file_name = f"lgpd-export-user-{user.id}-request-{request.id}.json"
    artifact_path = _PRIVACY_EXPORTS_DIR / file_name
    artifact_path.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":"), sort_keys=True),
        encoding="utf-8",
    )

    request.status = "completed"
    request.processed_at = now
    request.expires_at = now + timedelta(hours=_PRIVACY_EXPORT_TTL_HOURS)
    request.artifact_path = str(artifact_path)
    request.metadata_json = json.dumps({"format": "json", "file_name": file_name})
    request.updated_at = now
    session.commit()

    logger.info(
        "privacy_export_requested",
        request_id=request_id,
        user_id=user.id,
        lgpd_request_id=request.id,
        expires_at=_serialize_dt(request.expires_at),
    )
    return {
        "request": _privacy_request_to_dict(request),
        "status": "accepted",
    }


def _anonymized_email(user_id: int, now: datetime) -> str:
    return f"deleted-user-{user_id}-{int(now.timestamp())}@anon.local"


def request_account_deletion(session: Session, refresh_token: str, request_id: str) -> dict:
    lookup, user = _get_user_from_refresh_token(session, refresh_token, request_id)
    if user is None:
        return lookup or {"error_code": "UNAUTHORIZED"}

    now = datetime.now(timezone.utc)
    active_request = session.exec(
        select(LgpdRequest).where(
            LgpdRequest.user_id == user.id,
            LgpdRequest.request_type == "deletion",
            LgpdRequest.status.in_(("requested", "processing")),
        )
    ).first()
    if active_request is not None:
        return {
            "request": _privacy_request_to_dict(active_request),
            "status": "duplicate",
            "processing_deadline": (now + timedelta(days=7)).isoformat(),
        }

    request = LgpdRequest(
        user_id=user.id,
        request_type="deletion",
        status="processing",
        requested_at=now,
        updated_at=now,
        metadata_json=json.dumps({"retention": "audit_logs_anonymized"}),
    )
    session.add(request)

    user.email = _anonymized_email(user.id, now)
    user.full_name = "Deleted User"
    user.password_hash = _hash_password(secrets.token_urlsafe(24))
    user.is_active = False
    user.auth_version += 1
    user.assessment_level = None
    user.assessment_mode_preference = None
    user.assessment_answers_json = None
    user.assessment_completed_at = None
    user.updated_at = now

    active_tokens = session.exec(
        select(RefreshToken).where(
            RefreshToken.user_id == user.id,
            RefreshToken.revoked_at.is_(None),
        )
    ).all()
    for token in active_tokens:
        token.revoked_at = now

    request.status = "completed"
    request.processed_at = now
    request.updated_at = now
    session.commit()

    logger.info(
        "privacy_deletion_requested",
        request_id=request_id,
        user_id=user.id,
        lgpd_request_id=request.id,
    )
    return {
        "request": _privacy_request_to_dict(request),
        "status": "accepted",
        "processing_deadline": (now + timedelta(days=7)).isoformat(),
    }


def get_privacy_export_download(
    session: Session,
    refresh_token: str,
    lgpd_request_id: int,
    request_id: str,
) -> dict:
    lookup, user = _get_user_from_refresh_token(session, refresh_token, request_id)
    if user is None:
        return lookup or {"error_code": "UNAUTHORIZED"}

    export_request = session.exec(
        select(LgpdRequest).where(
            LgpdRequest.id == lgpd_request_id,
            LgpdRequest.request_type == "export",
        )
    ).first()
    if export_request is None:
        return {"error_code": "NOT_FOUND"}
    if export_request.user_id != user.id:
        return {"error_code": "FORBIDDEN"}
    if export_request.status != "completed":
        return {"error_code": "EXPORT_NOT_READY"}
    if not export_request.artifact_path:
        return {"error_code": "NOT_FOUND"}

    expires_at = _as_utc(export_request.expires_at)
    now = datetime.now(timezone.utc)
    if expires_at is None or expires_at <= now:
        return {"error_code": "EXPORT_EXPIRED"}

    artifact_path = Path(export_request.artifact_path)
    if not artifact_path.exists():
        return {"error_code": "NOT_FOUND"}

    content = artifact_path.read_bytes()
    logger.info(
        "privacy_export_downloaded",
        request_id=request_id,
        user_id=user.id,
        lgpd_request_id=export_request.id,
    )
    return {
        "request_id": export_request.id,
        "file_name": artifact_path.name,
        "content_type": "application/json",
        "content_base64": base64.b64encode(content).decode(),
    }


def get_trader_dashboard_performance(user: User, period: str) -> dict:
    period_map = {"7d": 7, "30d": 30, "90d": 90, "all": 180}
    if period not in period_map:
        return {"error_code": "INVALID_PERIOD"}

    days = period_map[period]
    user_bias = float(user.id % 17)
    base_portfolio = 100000.0 + (user_bias * 321.0)
    portfolio_step = 180.0 + ((user.id % 7) * 11.0)
    cdi_step = 130.0 + ((user.id % 3) * 4.0)

    points: list[dict] = []
    for index in range(days):
        day = days - index - 1
        date_value = (datetime.now(timezone.utc) - timedelta(days=day)).date().isoformat()
        volatility = ((index + user.id) % 5) * 9.5
        portfolio = round(base_portfolio + (index * portfolio_step) + volatility, 2)
        cdi = round(base_portfolio + (index * cdi_step), 2)
        points.append(
            {
                "date": date_value,
                "portfolio_value": portfolio,
                "cdi_value": cdi,
            }
        )

    pnl_absolute = round(points[-1]["portfolio_value"] - base_portfolio, 2)
    pnl_percent = round((pnl_absolute / base_portfolio) * 100, 2)
    return {
        "user_id": user.id,
        "period": period,
        "portfolio_vs_cdi": points,
        "accuracy_rate": round(68.0 + ((user.id % 9) * 0.9), 1),
        "pnl_absolute": pnl_absolute,
        "pnl_percent": pnl_percent,
    }
