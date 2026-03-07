from __future__ import annotations

from collections.abc import Generator
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.dashboard_service import DashboardService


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


def _patch_authenticated_trader(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.core import security

    def _fake_verify_id_token(_: str, check_revoked: bool = True) -> dict:
        assert check_revoked is True
        return {
            "uid": "uid-dashboard-1",
            "email": "trader@example.com",
            "role": "trader",
            "subscription": "active",
            "must_change_password": False,
        }

    monkeypatch.setattr(security, "get_firebase_app", lambda: None)
    monkeypatch.setattr(security.auth, "verify_id_token", _fake_verify_id_token)


class _DummyDashboardService:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def get_accuracy_status(self, *, uid: str) -> dict:
        self.calls.append(uid)
        return {
            "accuracy_available": True,
            "accuracy_rate_pct": 66.6667,
            "accuracy_sample_size": 3,
            "accuracy_formula_hint": "acertos / recomendacoes_com_resultado * 100",
            "last_data_update_at": "2026-03-07T10:00:00+00:00",
            "stale_data": False,
            "stale_threshold_hours": 24,
            "fallback_message": None,
        }


class _FakeSnapshot:
    def __init__(self, payload: dict):
        self._payload = payload

    def to_dict(self) -> dict:
        return dict(self._payload)


class _FakeQuery:
    def __init__(self, docs: list[dict]):
        self._docs = docs

    def stream(self):
        return [_FakeSnapshot(payload) for payload in self._docs]


class _FakeCollection:
    def __init__(self, docs: list[dict]):
        self._docs = docs

    def where(self, *_args, **_kwargs):
        return _FakeQuery(self._docs)


class _FakeDB:
    def __init__(self, *, recommendations: list[dict], operations: list[dict]):
        self._recommendations = recommendations
        self._operations = operations

    def collection(self, name: str):
        if name == "recommendations":
            return _FakeCollection(self._recommendations)
        if name == "operations":
            return _FakeCollection(self._operations)
        return _FakeCollection([])


def test_dashboard_accuracy_status_requires_authentication(client: TestClient) -> None:
    response = client.get("/api/v1/dashboard/accuracy-status")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_dashboard_accuracy_status_returns_success_wrapper(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import dashboard_router as dashboard_router_module

    _patch_authenticated_trader(monkeypatch)
    service = _DummyDashboardService()
    monkeypatch.setattr(dashboard_router_module, "get_dashboard_service", lambda: service)

    response = client.get("/api/v1/dashboard/accuracy-status", headers=auth_headers)

    assert response.status_code == 200
    payload = response.json()
    assert "data" in payload
    assert payload["data"]["accuracy_available"] is True
    assert payload["data"]["accuracy_sample_size"] == 3
    assert service.calls == ["uid-dashboard-1"]


def test_dashboard_service_accuracy_status_calculates_rate_and_freshness(monkeypatch: pytest.MonkeyPatch) -> None:
    now = datetime(2026, 3, 7, 12, 0, tzinfo=UTC)
    monkeypatch.setattr(DashboardService, "_now", staticmethod(lambda: now))

    recommendations = [
        {"user_id": "uid-dashboard-1", "result": "positive", "status": "completed"},
        {"user_id": "uid-dashboard-1", "result": "negative", "status": "completed"},
        {"user_id": "uid-dashboard-1", "outcome": "positive", "status": "completed"},
        {"user_id": "uid-dashboard-1", "result": "pending", "status": "pending"},
    ]
    operations = [
        {
            "user_id": "uid-dashboard-1",
            "timestamp": (now - timedelta(hours=2)).isoformat(),
        }
    ]

    service = DashboardService(db_client=_FakeDB(recommendations=recommendations, operations=operations))
    data = service.get_accuracy_status(uid="uid-dashboard-1")

    assert data["accuracy_available"] is True
    assert data["accuracy_sample_size"] == 3
    assert data["accuracy_rate_pct"] == pytest.approx(66.6667, rel=1e-4)
    assert data["last_data_update_at"] == (now - timedelta(hours=2)).isoformat()
    assert data["stale_data"] is False
    assert data["fallback_message"] is None


def test_dashboard_service_accuracy_status_fallback_and_stale(monkeypatch: pytest.MonkeyPatch) -> None:
    now = datetime(2026, 3, 7, 12, 0, tzinfo=UTC)
    monkeypatch.setattr(DashboardService, "_now", staticmethod(lambda: now))

    recommendations: list[dict] = []
    operations = [
        {
            "user_id": "uid-dashboard-1",
            "created_at": (now - timedelta(hours=30)).isoformat(),
        }
    ]

    service = DashboardService(db_client=_FakeDB(recommendations=recommendations, operations=operations))
    data = service.get_accuracy_status(uid="uid-dashboard-1")

    assert data["accuracy_available"] is False
    assert data["accuracy_rate_pct"] is None
    assert data["accuracy_sample_size"] == 0
    assert data["stale_data"] is True
    assert data["fallback_message"] == "Disponivel quando agentes estiverem operacionais"
