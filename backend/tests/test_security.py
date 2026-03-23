from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.core.exceptions import AppException
from app.core.security import verify_access_token
from app.main import app

client = TestClient(app)


def test_security_headers_are_set() -> None:
    response = client.get("/api/v1/health")
    assert response.headers.get("x-content-type-options") == "nosniff"
    assert response.headers.get("x-frame-options") == "DENY"


def _mock_verify_id_token(claims: dict):
    """Return a function that replaces auth.verify_id_token with static claims."""

    def _verify(_token, **_kwargs):
        return claims

    return _verify


def test_verify_access_token_rejects_expired_subscription(monkeypatch: pytest.MonkeyPatch) -> None:
    from firebase_admin import auth

    past = (datetime.now(UTC) - timedelta(days=30)).isoformat()
    claims = {
        "uid": "uid-expired",
        "email": "expired@test.com",
        "role": "trader",
        "subscription": "active",
        "subscription_expires_at": past,
    }
    monkeypatch.setattr(auth, "verify_id_token", _mock_verify_id_token(claims))
    monkeypatch.setattr(auth, "set_custom_user_claims", lambda *a, **kw: None)

    with patch("app.core.security.get_firebase_app"):
        with pytest.raises(AppException) as exc_info:
            verify_access_token("fake-token")
    assert exc_info.value.status_code == 403
    assert "expired" in exc_info.value.detail.lower()


def test_verify_access_token_allows_active_subscription(monkeypatch: pytest.MonkeyPatch) -> None:
    from firebase_admin import auth

    future = (datetime.now(UTC) + timedelta(days=365)).isoformat()
    claims = {
        "uid": "uid-active",
        "email": "active@test.com",
        "role": "trader",
        "subscription": "active",
        "subscription_expires_at": future,
    }
    monkeypatch.setattr(auth, "verify_id_token", _mock_verify_id_token(claims))

    with patch("app.core.security.get_firebase_app"):
        user_ctx = verify_access_token("fake-token")
    assert user_ctx.uid == "uid-active"
    assert user_ctx.subscription == "active"
    assert user_ctx.subscription_expires_at == future


def test_verify_access_token_allows_missing_expiration(monkeypatch: pytest.MonkeyPatch) -> None:
    from firebase_admin import auth

    claims = {
        "uid": "uid-legacy",
        "email": "legacy@test.com",
        "role": "trader",
        "subscription": "active",
    }
    monkeypatch.setattr(auth, "verify_id_token", _mock_verify_id_token(claims))

    with patch("app.core.security.get_firebase_app"):
        user_ctx = verify_access_token("fake-token")
    assert user_ctx.uid == "uid-legacy"
    assert user_ctx.subscription_expires_at is None
