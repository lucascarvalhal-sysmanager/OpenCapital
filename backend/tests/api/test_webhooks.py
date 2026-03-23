from __future__ import annotations

import json
from collections.abc import Generator
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def webhook_secret(monkeypatch: pytest.MonkeyPatch) -> str:
    from app.api.v1 import webhooks_router

    monkeypatch.setattr(webhooks_router.settings, "stripe_webhook_secret", "whsec_test")
    return "whsec_test"


def test_stripe_webhook_rejects_missing_signature(
    client: TestClient,
    webhook_secret: str,
) -> None:
    response = client.post(
        "/api/v1/webhooks/stripe",
        data=b'{}',
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_stripe_webhook_rejects_invalid_signature(
    client: TestClient,
    webhook_secret: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import stripe

    def _raise_sig_error(*_args, **_kwargs):
        raise stripe.error.SignatureVerificationError("bad sig", "sig_header")

    monkeypatch.setattr(stripe.Webhook, "construct_event", _raise_sig_error)

    response = client.post(
        "/api/v1/webhooks/stripe",
        data=b'{}',
        headers={"Content-Type": "application/json", "Stripe-Signature": "invalid"},
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_stripe_webhook_processes_valid_event(
    client: TestClient,
    webhook_secret: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import stripe
    from app.api.v1 import webhooks_router

    fake_event = SimpleNamespace(
        id="evt_test_123",
        type="payment_intent.succeeded",
        data=SimpleNamespace(object=SimpleNamespace(id="pi_test", metadata={"user_uid": "uid1"})),
    )

    monkeypatch.setattr(stripe.Webhook, "construct_event", lambda *_a, **_kw: fake_event)

    class _DummyService:
        def process_webhook_event(self, event, request_id: str):
            return {"event_id": event.id, "status": "processed", "duplicate": False}

    monkeypatch.setattr(webhooks_router, "get_stripe_service", lambda: _DummyService())

    response = client.post(
        "/api/v1/webhooks/stripe",
        data=b'{}',
        headers={"Content-Type": "application/json", "Stripe-Signature": "valid_sig"},
    )
    assert response.status_code == 200
    assert response.json()["data"]["duplicate"] is False
    assert response.json()["data"]["status"] == "processed"


def test_stripe_webhook_handles_duplicate_event(
    client: TestClient,
    webhook_secret: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import stripe
    from app.api.v1 import webhooks_router

    fake_event = SimpleNamespace(
        id="evt_dup_123",
        type="payment_intent.succeeded",
        data=SimpleNamespace(object=SimpleNamespace(id="pi_test", metadata={})),
    )

    monkeypatch.setattr(stripe.Webhook, "construct_event", lambda *_a, **_kw: fake_event)

    class _DummyService:
        def process_webhook_event(self, event, request_id: str):
            return {"event_id": event.id, "status": "duplicate", "duplicate": True}

    monkeypatch.setattr(webhooks_router, "get_stripe_service", lambda: _DummyService())

    response = client.post(
        "/api/v1/webhooks/stripe",
        data=b'{}',
        headers={"Content-Type": "application/json", "Stripe-Signature": "valid_sig"},
    )
    assert response.status_code == 200
    assert response.json()["data"]["duplicate"] is True
