from __future__ import annotations

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client


def test_protected_endpoint_requires_bearer_token(client: TestClient) -> None:
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_protected_endpoint_rejects_cancelled_subscription(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.core import security

    def _fake_verify_id_token(_: str, check_revoked: bool = True) -> dict:
        assert check_revoked is True
        return {
            "uid": "u-1",
            "email": "trader@example.com",
            "role": "trader",
            "subscription": "cancelled",
        }

    monkeypatch.setattr(security, "get_firebase_app", lambda: None)
    monkeypatch.setattr(security.auth, "verify_id_token", _fake_verify_id_token)
    response = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer token"})

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "SUBSCRIPTION_REQUIRED"


def test_require_role_blocks_insufficient_role(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.core import security

    def _fake_verify_id_token(_: str, check_revoked: bool = True) -> dict:
        assert check_revoked is True
        return {
            "uid": "u-2",
            "email": "trader@example.com",
            "role": "trader",
            "subscription": "active",
        }

    monkeypatch.setattr(security, "get_firebase_app", lambda: None)
    monkeypatch.setattr(security.auth, "verify_id_token", _fake_verify_id_token)
    response = client.get("/api/v1/auth/admin-only", headers={"Authorization": "Bearer token"})

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


def test_rate_limit_returns_429(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.core import security

    def _fake_verify_id_token(_: str, check_revoked: bool = True) -> dict:
        assert check_revoked is True
        return {
            "uid": "u-3",
            "email": "admin@example.com",
            "role": "admin",
            "subscription": "active",
        }

    monkeypatch.setattr(security, "get_firebase_app", lambda: None)
    monkeypatch.setattr(security.auth, "verify_id_token", _fake_verify_id_token)
    headers = {"Authorization": "Bearer token", "X-CSRF-Token": "ok", "Origin": "http://localhost:3000"}

    for _ in range(4):
        response = client.post("/api/v1/auth/sensitive-action", headers=headers)

    assert response.status_code == 429
    assert response.json()["error"]["code"] == "RATE_LIMITED"


def test_state_changing_requests_require_origin(client: TestClient) -> None:
    response = client.post("/api/v1/auth/sensitive-action")
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "CSRF_FAILED"
