from __future__ import annotations

from collections.abc import Generator
from datetime import UTC, datetime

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
        self.calls: list[dict[str, str]] = []

    def get_performance(self, *, uid: str, period: str) -> dict:
        self.calls.append({"uid": uid, "period": period})
        return {
            "kpis": {
                "total_return_pct": 4.5,
                "vs_cdi_multiple": 1.8,
                "current_balance_cents": 10_450_000,
            },
            "series": [
                {"date": "2026-03-01", "portfolio_return_pct": 1.1, "cdi_return_pct": 0.2},
                {"date": "2026-03-02", "portfolio_return_pct": 2.0, "cdi_return_pct": 0.3},
            ],
            "period": period,
            "empty_state": False,
            "updated_at": "2026-03-07T00:00:00+00:00",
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
    def __init__(self, docs: list[dict]):
        self._docs = docs

    def collection(self, _name: str):
        return _FakeCollection(self._docs)


def test_dashboard_performance_requires_authentication(client: TestClient) -> None:
    response = client.get("/api/v1/dashboard/performance")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_dashboard_performance_returns_success_wrapper(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import dashboard_router as dashboard_router_module

    _patch_authenticated_trader(monkeypatch)
    service = _DummyDashboardService()
    monkeypatch.setattr(dashboard_router_module, "get_dashboard_service", lambda: service)

    response = client.get("/api/v1/dashboard/performance?period=30d", headers=auth_headers)

    assert response.status_code == 200
    payload = response.json()
    assert "data" in payload
    assert "meta" in payload
    assert payload["data"]["period"] == "30d"
    assert payload["data"]["kpis"]["vs_cdi_multiple"] == 1.8
    assert service.calls == [{"uid": "uid-dashboard-1", "period": "30d"}]


def test_dashboard_performance_rejects_non_trader_role(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.core import security

    def _fake_verify_id_token(_: str, check_revoked: bool = True) -> dict:
        assert check_revoked is True
        return {
            "uid": "uid-dashboard-1",
            "email": "admin@example.com",
            "role": "admin",
            "subscription": "active",
        }

    monkeypatch.setattr(security, "get_firebase_app", lambda: None)
    monkeypatch.setattr(security.auth, "verify_id_token", _fake_verify_id_token)

    response = client.get("/api/v1/dashboard/performance?period=7d", headers=auth_headers)
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


def test_dashboard_performance_accepts_token_without_role_claim(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import dashboard_router as dashboard_router_module
    from app.core import security

    def _fake_verify_id_token(_: str, check_revoked: bool = True) -> dict:
        assert check_revoked is True
        return {
            "uid": "uid-dashboard-1",
            "email": "trader@example.com",
            "subscription": "active",
        }

    monkeypatch.setattr(security, "get_firebase_app", lambda: None)
    monkeypatch.setattr(security.auth, "verify_id_token", _fake_verify_id_token)
    monkeypatch.setattr(dashboard_router_module, "get_dashboard_service", lambda: _DummyDashboardService())

    response = client.get("/api/v1/dashboard/performance?period=30d", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["data"]["period"] == "30d"


def test_dashboard_performance_rejects_invalid_period(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    _patch_authenticated_trader(monkeypatch)
    response = client.get("/api/v1/dashboard/performance?period=invalid", headers=auth_headers)
    assert response.status_code == 422


def test_dashboard_service_generates_series_and_kpis() -> None:
    docs = [
        {
            "user_id": "uid-dashboard-1",
            "timestamp": datetime(2026, 3, 1, 12, 0, tzinfo=UTC).isoformat(),
            "pnl": 100.0,
        },
        {
            "user_id": "uid-dashboard-1",
            "timestamp": datetime(2026, 3, 2, 12, 0, tzinfo=UTC).isoformat(),
            "pnl": -25.0,
        },
    ]
    service = DashboardService(db_client=_FakeDB(docs))
    data = service.get_performance(uid="uid-dashboard-1", period="all")

    assert data["empty_state"] is False
    assert data["kpis"]["current_balance_cents"] == 10_007_500
    assert data["kpis"]["total_return_pct"] == 0.075
    assert len(data["series"]) == 2
    assert data["series"][0]["date"] == "2026-03-01"
    assert data["series"][1]["date"] == "2026-03-02"


def test_dashboard_service_returns_empty_state_without_operations() -> None:
    service = DashboardService(db_client=_FakeDB([]))
    data = service.get_performance(uid="uid-dashboard-1", period="30d")

    assert data["empty_state"] is True
    assert data["series"] == []
    assert data["kpis"]["current_balance_cents"] == 10_000_000
