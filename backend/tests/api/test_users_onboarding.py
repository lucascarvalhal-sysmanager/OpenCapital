from __future__ import annotations

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def auth_headers() -> dict[str, str]:
    return {
        "Authorization": "Bearer token",
        "Origin": "http://localhost:3000",
        "X-CSRF-Token": "csrf-token",
    }


def _patch_authenticated_user(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.core import security

    def _fake_verify_id_token(_: str, check_revoked: bool = True) -> dict:
        assert check_revoked is True
        return {
            "uid": "uid-terms-1",
            "email": "terms@example.com",
            "role": "trader",
            "subscription": "active",
            "must_change_password": False,
        }

    monkeypatch.setattr(security, "get_firebase_app", lambda: None)
    monkeypatch.setattr(security.auth, "verify_id_token", _fake_verify_id_token)


class _DummyUserService:
    def __init__(self) -> None:
        self.status = {
            "terms_accepted": False,
            "terms_accepted_at": None,
            "assessment_completed": False,
        }
        self.consent_calls: list[dict] = []

    def get_onboarding_status(self, uid: str) -> dict:
        assert uid == "uid-terms-1"
        return dict(self.status)

    def record_terms_consent(
        self,
        *,
        uid: str,
        terms_version: str,
        lgpd_consent_version: str,
        consent_source: str,
        request_id: str,
    ) -> dict:
        assert uid == "uid-terms-1"
        self.consent_calls.append(
            {
                "terms_version": terms_version,
                "lgpd_consent_version": lgpd_consent_version,
                "consent_source": consent_source,
                "request_id": request_id,
            }
        )
        self.status["terms_accepted"] = True
        self.status["terms_accepted_at"] = self.status["terms_accepted_at"] or "2026-03-07T10:00:00+00:00"
        return dict(self.status)


def test_get_onboarding_status_requires_authentication(client: TestClient) -> None:
    response = client.get("/api/v1/users/me/onboarding-status")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_get_onboarding_status_returns_current_flags(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import users_router as users_router_module

    _patch_authenticated_user(monkeypatch)
    service = _DummyUserService()
    monkeypatch.setattr(users_router_module, "get_user_service", lambda: service)

    response = client.get("/api/v1/users/me/onboarding-status", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["data"] == {
        "terms_accepted": False,
        "terms_accepted_at": None,
        "assessment_completed": False,
    }


def test_terms_consent_rejects_invalid_payload(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    _patch_authenticated_user(monkeypatch)

    response = client.post(
        "/api/v1/users/me/terms-consent",
        headers=auth_headers,
        json={
            "terms_accepted": False,
            "lgpd_consent": True,
            "terms_version": "2026-03-07",
            "lgpd_consent_version": "2026-03-07",
            "consent_source": "onboarding_terms_page",
        },
    )

    assert response.status_code == 422


def test_terms_consent_success_and_idempotency(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import users_router as users_router_module

    _patch_authenticated_user(monkeypatch)
    service = _DummyUserService()
    monkeypatch.setattr(users_router_module, "get_user_service", lambda: service)

    payload = {
        "terms_accepted": True,
        "lgpd_consent": True,
        "terms_version": "2026-03-07",
        "lgpd_consent_version": "2026-03-07",
        "consent_source": "onboarding_terms_page",
    }

    first = client.post("/api/v1/users/me/terms-consent", headers=auth_headers, json=payload)
    second = client.post("/api/v1/users/me/terms-consent", headers=auth_headers, json=payload)

    assert first.status_code == 200
    assert first.json()["data"]["terms_accepted"] is True
    assert first.json()["data"]["terms_accepted_at"] == "2026-03-07T10:00:00+00:00"
    assert first.json()["data"]["next_step"] == "/onboarding/assessment"

    assert second.status_code == 200
    assert second.json()["data"]["terms_accepted"] is True
    assert second.json()["data"]["terms_accepted_at"] == "2026-03-07T10:00:00+00:00"

    assert len(service.consent_calls) == 2


def test_onboarding_status_accepts_authenticated_user_without_role_claim(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import users_router as users_router_module
    from app.core import security

    class _NoRoleUserService(_DummyUserService):
        pass

    def _fake_verify_id_token_without_role(_: str, check_revoked: bool = True) -> dict:
        assert check_revoked is True
        return {
            "uid": "uid-terms-1",
            "email": "terms@example.com",
            "subscription": "active",
        }

    monkeypatch.setattr(security, "get_firebase_app", lambda: None)
    monkeypatch.setattr(security.auth, "verify_id_token", _fake_verify_id_token_without_role)
    monkeypatch.setattr(users_router_module, "get_user_service", lambda: _NoRoleUserService())

    response = client.get("/api/v1/users/me/onboarding-status", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["data"]["terms_accepted"] is False
