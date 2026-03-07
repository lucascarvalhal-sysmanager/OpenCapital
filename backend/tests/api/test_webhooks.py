from __future__ import annotations

import hashlib
import hmac
import json
from collections.abc import Generator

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

    monkeypatch.setattr(webhooks_router.settings, "hotmart_webhook_secret", "test-secret")
    return "test-secret"


@pytest.fixture()
def hottok_secret(monkeypatch: pytest.MonkeyPatch) -> str:
    from app.api.v1 import webhooks_router

    monkeypatch.setattr(webhooks_router.settings, "hotmart_hottok_secret", "test-hottok")
    return "test-hottok"


def _signature(body: bytes, secret: str) -> str:
    return hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()


def test_hotmart_webhook_rejects_invalid_hmac(
    client: TestClient,
    webhook_secret: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.api.v1 import webhooks_router

    called = {"count": 0}

    class _DummyService:
        def process_hotmart_event(self, *_args, **_kwargs):
            called["count"] += 1
            return {"processed": True}

    monkeypatch.setattr(webhooks_router, "get_hotmart_service", lambda: _DummyService())
    payload = {"request_id": "req-1", "event": "PURCHASE_APPROVED", "buyer": {"email": "a@b.com"}}
    body = json.dumps(payload).encode("utf-8")
    response = client.post(
        "/api/v1/webhooks/hotmart",
        data=body,
        headers={"Content-Type": "application/json", "X-Hotmart-Hmac-SHA256": "invalid"},
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"
    assert called["count"] == 0


def test_hotmart_webhook_processes_valid_purchase(
    client: TestClient,
    webhook_secret: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.api.v1 import webhooks_router

    class _DummyService:
        def process_hotmart_event(self, event, request_id: str):
            assert event.request_id == "req-2"
            assert request_id
            return {"event_type": event.event_type, "duplicate": False}

    monkeypatch.setattr(webhooks_router, "get_hotmart_service", lambda: _DummyService())
    payload = {"request_id": "req-2", "event": "PURCHASE_APPROVED", "buyer": {"email": "buyer@example.com"}}
    body = json.dumps(payload).encode("utf-8")
    response = client.post(
        "/api/v1/webhooks/hotmart",
        data=body,
        headers={"Content-Type": "application/json", "X-Hotmart-Hmac-SHA256": _signature(body, webhook_secret)},
    )

    assert response.status_code == 200
    assert response.json()["data"]["duplicate"] is False
    assert response.json()["data"]["event_type"] == "purchase_approved"
    assert "request_id" in response.json()["meta"]


def test_hotmart_webhook_processes_valid_hottok(
    client: TestClient,
    hottok_secret: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.api.v1 import webhooks_router

    class _DummyService:
        def process_hotmart_event(self, event, request_id: str):
            assert event.request_id == "req-ht-1"
            assert request_id
            return {"event_type": event.event_type, "duplicate": False}

    monkeypatch.setattr(webhooks_router, "get_hotmart_service", lambda: _DummyService())
    payload = {"request_id": "req-ht-1", "event": "PURCHASE_APPROVED", "buyer": {"email": "buyer@example.com"}}
    body = json.dumps(payload).encode("utf-8")
    response = client.post(
        "/api/v1/webhooks/hotmart",
        data=body,
        headers={"Content-Type": "application/json", "X-Hotmart-Hottok": hottok_secret},
    )

    assert response.status_code == 200
    assert response.json()["data"]["duplicate"] is False
    assert response.json()["data"]["event_type"] == "purchase_approved"


def test_hotmart_webhook_rejects_malformed_payload(
    client: TestClient,
    webhook_secret: str,
) -> None:
    body = b'{"request_id":"req-3"}'
    response = client.post(
        "/api/v1/webhooks/hotmart",
        data=body,
        headers={"Content-Type": "application/json", "X-Hotmart-Hmac-SHA256": _signature(body, webhook_secret)},
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_PAYLOAD"
