from __future__ import annotations

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.user_service import UserService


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
            "uid": "uid-assessment-1",
            "email": "assessment@example.com",
            "subscription": "active",
        }

    monkeypatch.setattr(security, "get_firebase_app", lambda: None)
    monkeypatch.setattr(security.auth, "verify_id_token", _fake_verify_id_token)


class _DummyAssessmentService:
    def __init__(self) -> None:
        self.profile = {
            "trader_level": None,
            "assessment_completed": False,
            "assessment_completed_at": None,
            "education_profile_level": None,
            "mission_profile_level": None,
        }
        self.calls: list[dict] = []

    def get_profile(self, uid: str) -> dict:
        assert uid == "uid-assessment-1"
        return dict(self.profile)

    def record_assessment(
        self,
        *,
        uid: str,
        user_name: str,
        investment_profile: str,
        investment_mode: str,
        experience_years: str,
        risk_tolerance_level: str,
        market_knowledge: str,
        assessment_version: str,
        assessment_source: str,
        request_id: str,
    ) -> dict:
        assert uid == "uid-assessment-1"
        self.calls.append(
            {
                "user_name": user_name,
                "investment_profile": investment_profile,
                "investment_mode": investment_mode,
                "experience_years": experience_years,
                "risk_tolerance_level": risk_tolerance_level,
                "market_knowledge": market_knowledge,
                "assessment_version": assessment_version,
                "assessment_source": assessment_source,
                "request_id": request_id,
            }
        )
        self.profile["trader_level"] = "intermediario"
        self.profile["assessment_completed"] = True
        self.profile["assessment_completed_at"] = self.profile["assessment_completed_at"] or "2026-03-07T11:00:00+00:00"
        self.profile["education_profile_level"] = "intermediario"
        self.profile["mission_profile_level"] = "intermediario"
        return dict(self.profile)


class _FakeSnapshot:
    def __init__(self, exists: bool, payload: dict | None = None):
        self.exists = exists
        self._payload = payload or {}

    def to_dict(self) -> dict:
        return dict(self._payload)


class _FakeDoc:
    def __init__(self, path: str, store: dict[str, dict]):
        self.path = path
        self.store = store

    def get(self):
        return _FakeSnapshot(self.path in self.store, self.store.get(self.path))

    def set(self, payload: dict, merge: bool = False):
        current = self.store.get(self.path, {})
        self.store[self.path] = {**current, **payload} if merge else dict(payload)

    def collection(self, name: str):
        return _FakeCollection(f"{self.path}/{name}", self.store)


class _FakeCollection:
    def __init__(self, prefix: str, store: dict[str, dict]):
        self.prefix = prefix
        self.store = store

    def document(self, doc_id: str = "auto"):
        if doc_id == "auto":
            doc_id = f"doc-{len(self.store) + 1}"
        return _FakeDoc(f"{self.prefix}/{doc_id}", self.store)


class _FakeDB:
    def __init__(self) -> None:
        self.store: dict[str, dict] = {}

    def collection(self, name: str):
        return _FakeCollection(name, self.store)


def test_assessment_requires_authentication(client: TestClient) -> None:
    response = client.post(
        "/api/v1/users/me/assessment",
        headers={"Origin": "http://localhost:3000", "X-CSRF-Token": "csrf-token"},
        json={
            "user_name": "Alex",
            "investment_profile": "equilibrado",
            "investment_mode": "medio_prazo",
            "experience_years": "2_5",
            "risk_tolerance_level": "medio",
            "market_knowledge": "intermediario",
            "assessment_version": "2026-03-07",
            "assessment_source": "onboarding_assessment_wizard",
        },
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_assessment_rejects_invalid_payload(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    _patch_authenticated_user(monkeypatch)

    response = client.post(
        "/api/v1/users/me/assessment",
        headers=auth_headers,
        json={
            "user_name": "",
            "investment_profile": "equilibrado",
            "investment_mode": "medio_prazo",
            "experience_years": "2_5",
            "risk_tolerance_level": "medio",
            "market_knowledge": "intermediario",
            "assessment_version": "2026-03-07",
            "assessment_source": "onboarding_assessment_wizard",
        },
    )

    assert response.status_code == 422


def test_assessment_success_and_idempotency(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import users_router as users_router_module

    _patch_authenticated_user(monkeypatch)
    service = _DummyAssessmentService()
    monkeypatch.setattr(users_router_module, "get_user_service", lambda: service)

    payload = {
        "user_name": "Alex",
        "investment_profile": "equilibrado",
        "investment_mode": "medio_prazo",
        "experience_years": "2_5",
        "risk_tolerance_level": "medio",
        "market_knowledge": "intermediario",
        "assessment_version": "2026-03-07",
        "assessment_source": "onboarding_assessment_wizard",
    }

    first = client.post("/api/v1/users/me/assessment", headers=auth_headers, json=payload)
    second = client.post("/api/v1/users/me/assessment", headers=auth_headers, json=payload)

    assert first.status_code == 200
    assert first.json()["data"]["trader_level"] == "intermediario"
    assert first.json()["data"]["assessment_completed"] is True
    assert first.json()["data"]["assessment_completed_at"] == "2026-03-07T11:00:00+00:00"
    assert first.json()["data"]["next_step"] == "/dashboard"

    assert second.status_code == 200
    assert second.json()["data"]["assessment_completed_at"] == "2026-03-07T11:00:00+00:00"
    assert len(service.calls) == 2


def test_profile_exposes_assessment_fields(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import users_router as users_router_module

    _patch_authenticated_user(monkeypatch)
    service = _DummyAssessmentService()
    service.profile.update(
        {
            "trader_level": "avancado",
            "assessment_completed": True,
            "assessment_completed_at": "2026-03-07T11:30:00+00:00",
        }
    )
    monkeypatch.setattr(users_router_module, "get_user_service", lambda: service)

    response = client.get("/api/v1/users/me/profile", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["data"]["trader_level"] == "avancado"
    assert response.json()["data"]["assessment_completed"] is True
    assert response.json()["data"]["assessment_completed_at"] == "2026-03-07T11:30:00+00:00"


def test_user_service_assessment_classification_levels() -> None:
    service = UserService(db_client=_FakeDB())

    beginner = service.record_assessment(
        uid="u-1",
        user_name="A",
        investment_profile="preservacao",
        investment_mode="longo_prazo",
        experience_years="0_1",
        risk_tolerance_level="baixo",
        market_knowledge="basico",
        assessment_version="2026-03-07",
        assessment_source="onboarding_assessment_wizard",
        request_id="req-1",
    )
    advanced = service.record_assessment(
        uid="u-2",
        user_name="B",
        investment_profile="crescimento",
        investment_mode="curto_prazo",
        experience_years="6_plus",
        risk_tolerance_level="alto",
        market_knowledge="avancado",
        assessment_version="2026-03-07",
        assessment_source="onboarding_assessment_wizard",
        request_id="req-2",
    )

    assert beginner["trader_level"] == "iniciante"
    assert advanced["trader_level"] == "avancado"


def test_user_service_assessment_is_idempotent_for_completion_timestamp() -> None:
    service = UserService(db_client=_FakeDB())

    first = service.record_assessment(
        uid="u-3",
        user_name="C",
        investment_profile="equilibrado",
        investment_mode="medio_prazo",
        experience_years="2_5",
        risk_tolerance_level="medio",
        market_knowledge="intermediario",
        assessment_version="2026-03-07",
        assessment_source="onboarding_assessment_wizard",
        request_id="req-3a",
    )
    second = service.record_assessment(
        uid="u-3",
        user_name="C",
        investment_profile="equilibrado",
        investment_mode="medio_prazo",
        experience_years="2_5",
        risk_tolerance_level="medio",
        market_knowledge="intermediario",
        assessment_version="2026-03-07",
        assessment_source="onboarding_assessment_wizard",
        request_id="req-3b",
    )

    assert first["assessment_completed_at"] is not None
    assert second["assessment_completed_at"] == first["assessment_completed_at"]
