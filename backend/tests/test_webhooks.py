import hashlib
import hmac
import json
from concurrent.futures import ThreadPoolExecutor

from sqlmodel import SQLModel, Session, delete, select

from app.core.database import engine
from app.core.security import hash_refresh_token
from app.models.refresh_token import RefreshToken
from app.models.terms_acceptance import TermsAcceptance
from app.models.user import User
from app.models.webhook_event import WebhookEvent
from app.services.auth_service import process_hotmart_subscription_revoked
from app.services.email_service import EmailDeliveryError, set_email_sender


def _payload() -> dict:
    return {
        "id": "evt-123",
        "event": "purchase.approved",
        "data": {
            "buyer": {
                "name": "Trader One",
                "email": "trader1@example.com",
            }
        },
    }


def _sign(secret: str, payload: dict) -> str:
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()
    return hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()


def _truncate_tables() -> None:
    SQLModel.metadata.drop_all(engine)
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        session.exec(delete(WebhookEvent))
        session.exec(delete(TermsAcceptance))
        session.exec(delete(User))
        session.commit()


def test_hotmart_webhook_valid_signature_creates_user(client):
    _truncate_tables()
    payload = _payload()
    signature = _sign("test-webhook-secret", payload)

    response = client.post(
        "/api/v1/webhooks/hotmart",
        json=payload,
        headers={"X-Hotmart-Signature": signature},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["error"] is None
    assert body["data"]["status"] in {"accepted", "duplicate"}
    assert "temporary_password" not in body["data"]
    assert "meta" in body
    assert body["meta"]["request_id"]
    assert body["meta"]["timestamp"]

    with Session(engine) as session:
        users = session.exec(select(User)).all()
        assert len(users) == 1
        assert users[0].email == "trader1@example.com"
        assert users[0].password_hash.startswith("pbkdf2_sha256$")


def test_hotmart_webhook_invalid_signature_rejected(client):
    _truncate_tables()
    payload = _payload()

    response = client.post(
        "/api/v1/webhooks/hotmart",
        json=payload,
        headers={"X-Hotmart-Signature": "invalid"},
    )

    assert response.status_code == 401
    body = response.json()
    assert body["data"] is None
    assert body["error"]["code"] == "WEBHOOK_UNAUTHORIZED"
    assert "meta" in body


def test_hotmart_webhook_invalid_email_format_rejected(client):
    _truncate_tables()
    payload = _payload()
    payload["data"]["buyer"]["email"] = "not-an-email"
    signature = _sign("test-webhook-secret", payload)
    response = client.post(
        "/api/v1/webhooks/hotmart",
        json=payload,
        headers={"X-Hotmart-Signature": signature},
    )
    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == "WEBHOOK_INVALID_PAYLOAD"


def test_hotmart_webhook_is_idempotent_on_duplicate_event(client):
    _truncate_tables()
    payload = _payload()
    signature = _sign("test-webhook-secret", payload)

    first = client.post(
        "/api/v1/webhooks/hotmart",
        json=payload,
        headers={"X-Hotmart-Signature": signature},
    )
    second = client.post(
        "/api/v1/webhooks/hotmart",
        json=payload,
        headers={"X-Hotmart-Signature": signature},
    )

    assert first.status_code == 200
    assert second.status_code == 200

    with Session(engine) as session:
        users = session.exec(select(User)).all()
        events = session.exec(select(WebhookEvent)).all()
        assert len(users) == 1
        assert len(events) == 1


def test_hotmart_webhook_returns_retryable_error_on_email_failure(client):
    _truncate_tables()
    payload = _payload()
    signature = _sign("test-webhook-secret", payload)

    class _AlwaysFailSender:
        def __call__(self, *_args, **_kwargs):
            raise EmailDeliveryError("smtp down")

    set_email_sender(_AlwaysFailSender())
    try:
        response = client.post(
            "/api/v1/webhooks/hotmart",
            json=payload,
            headers={"X-Hotmart-Signature": signature},
        )
    finally:
        set_email_sender(None)

    assert response.status_code == 503
    body = response.json()
    assert body["error"]["code"] == "WEBHOOK_RETRYABLE_ERROR"
    assert "meta" in body


def test_hotmart_webhook_existing_user_does_not_reset_password(client):
    _truncate_tables()
    original_hash = "pbkdf2_sha256$210000$salt$hash"
    with Session(engine) as session:
        session.add(
            User(
                email="trader1@example.com",
                full_name="Trader One",
                role="trader",
                password_hash=original_hash,
                is_active=True,
            )
        )
        session.commit()

    payload = _payload()
    payload["id"] = "evt-456"
    signature = _sign("test-webhook-secret", payload)
    response = client.post(
        "/api/v1/webhooks/hotmart",
        json=payload,
        headers={"X-Hotmart-Signature": signature},
    )
    assert response.status_code == 200
    with Session(engine) as session:
        user = session.exec(select(User).where(User.email == "trader1@example.com")).one()
        assert user.password_hash == original_hash


def test_hotmart_webhook_metrics_endpoint_returns_counters(client):
    from app.core.config import settings

    original_debug = settings.debug
    settings.debug = True
    try:
        response = client.get("/api/v1/webhooks/hotmart/metrics")
        assert response.status_code == 200
        body = response.json()
        assert body["error"] is None
        assert "meta" in body
        assert isinstance(body["data"], dict)
    finally:
        settings.debug = original_debug


def test_hotmart_webhook_metrics_endpoint_blocked_in_production(client):
    from app.core.config import settings

    original_debug = settings.debug
    settings.debug = False
    try:
        response = client.get("/api/v1/webhooks/hotmart/metrics")
        assert response.status_code == 403
    finally:
        settings.debug = original_debug


def test_hotmart_webhook_purchase_canceled_revokes_access_and_tokens(client):
    _truncate_tables()
    with Session(engine) as session:
        user = User(
            email="trader1@example.com",
            full_name="Trader One",
            role="trader",
            password_hash="pbkdf2_sha256$210000$salt$hash",
            is_active=True,
        )
        session.add(user)
        session.commit()
        session.refresh(user)
        session.add(
            RefreshToken(
                user_id=user.id,
                token_id_hash=hash_refresh_token("refresh-token"),
                expires_at=user.created_at.replace(year=user.created_at.year + 1),
            )
        )
        session.commit()

    payload = _payload()
    payload["id"] = "evt-canceled-1"
    payload["event"] = "purchase.canceled"
    signature = _sign("test-webhook-secret", payload)

    response = client.post(
        "/api/v1/webhooks/hotmart",
        json=payload,
        headers={"X-Hotmart-Signature": signature},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["error"] is None
    assert body["data"]["status"] == "accepted"
    assert body["data"]["access_revoked"] is True
    assert body["meta"]["request_id"]
    assert body["meta"]["timestamp"]

    with Session(engine) as session:
        user = session.exec(select(User).where(User.email == "trader1@example.com")).one()
        assert user.is_active is False
        token = session.exec(select(RefreshToken).where(RefreshToken.user_id == user.id)).one()
        assert token.revoked_at is not None


def test_hotmart_webhook_subscription_expired_is_idempotent(client):
    _truncate_tables()
    with Session(engine) as session:
        session.add(
            User(
                email="trader1@example.com",
                full_name="Trader One",
                role="trader",
                password_hash="pbkdf2_sha256$210000$salt$hash",
                is_active=True,
            )
        )
        session.commit()

    payload = _payload()
    payload["id"] = "evt-expired-1"
    payload["event"] = "subscription.expired"
    signature = _sign("test-webhook-secret", payload)

    first = client.post(
        "/api/v1/webhooks/hotmart",
        json=payload,
        headers={"X-Hotmart-Signature": signature},
    )
    second = client.post(
        "/api/v1/webhooks/hotmart",
        json=payload,
        headers={"X-Hotmart-Signature": signature},
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()["data"]["status"] == "duplicate"

    with Session(engine) as session:
        events = session.exec(
            select(WebhookEvent).where(WebhookEvent.event_id == "evt-expired-1")
        ).all()
        assert len(events) == 1


def test_hotmart_webhook_revocation_handles_concurrent_duplicate_event():
    _truncate_tables()
    with Session(engine) as session:
        session.add(
            User(
                email="trader1@example.com",
                full_name="Trader One",
                role="trader",
                password_hash="pbkdf2_sha256$210000$salt$hash",
                is_active=True,
            )
        )
        session.commit()

    payload = _payload()
    payload["id"] = "evt-concurrent-1"
    payload["event"] = "subscription.expired"

    def _worker(request_id: str) -> str:
        with Session(engine) as session:
            result = process_hotmart_subscription_revoked(
                session=session,
                payload=payload,
                request_id=request_id,
            )
            return result["status"]

    with ThreadPoolExecutor(max_workers=2) as executor:
        outcomes = list(executor.map(_worker, ["req-1", "req-2"]))

    assert sorted(outcomes) == ["accepted", "duplicate"]
    with Session(engine) as session:
        events = session.exec(
            select(WebhookEvent).where(WebhookEvent.event_id == "evt-concurrent-1")
        ).all()
        assert len(events) == 1
