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
        self.calls: list[dict[str, str | int | None]] = []

    def get_history(
        self,
        *,
        uid: str,
        period: str,
        market: str | None,
        asset: str | None,
        page: int,
        page_size: int,
    ) -> dict:
        self.calls.append(
            {
                "uid": uid,
                "period": period,
                "market": market,
                "asset": asset,
                "page": page,
                "page_size": page_size,
            }
        )
        return {
            "items": [
                {
                    "operation_id": "op-1",
                    "timestamp": "2026-03-05T10:00:00+00:00",
                    "asset": "PETR4",
                    "market": "b3",
                    "entry_price_cents": 12500,
                    "exit_price_cents": 13250,
                    "volume": 10,
                    "pnl_cents": 750,
                }
            ],
            "filters": {"period": period, "market": market, "asset": asset},
            "pagination": {"page": page, "page_size": page_size, "total": 1, "total_pages": 1},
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


def test_dashboard_history_requires_authentication(client: TestClient) -> None:
    response = client.get("/api/v1/dashboard/history")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_dashboard_history_returns_success_wrapper(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import dashboard_router as dashboard_router_module

    _patch_authenticated_trader(monkeypatch)
    service = _DummyDashboardService()
    monkeypatch.setattr(dashboard_router_module, "get_dashboard_service", lambda: service)

    response = client.get(
        "/api/v1/dashboard/history?period=30d&market=b3&asset=PETR&page=2&page_size=20",
        headers=auth_headers,
    )

    assert response.status_code == 200
    payload = response.json()
    assert "data" in payload
    assert payload["data"]["pagination"]["page"] == 2
    assert payload["data"]["items"][0]["asset"] == "PETR4"
    assert service.calls == [
        {
            "uid": "uid-dashboard-1",
            "period": "30d",
            "market": "b3",
            "asset": "PETR",
            "page": 2,
            "page_size": 20,
        }
    ]


def test_dashboard_history_rejects_invalid_page_size(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    _patch_authenticated_trader(monkeypatch)
    response = client.get("/api/v1/dashboard/history?page_size=999", headers=auth_headers)
    assert response.status_code == 422


def test_dashboard_history_rejects_invalid_period(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    _patch_authenticated_trader(monkeypatch)
    response = client.get("/api/v1/dashboard/history?period=invalid", headers=auth_headers)
    assert response.status_code == 422


def test_dashboard_service_history_filters_orders_and_paginate() -> None:
    docs = [
        {
            "user_id": "uid-dashboard-1",
            "id": "op-1",
            "timestamp": datetime(2026, 3, 5, 15, 0, tzinfo=UTC).isoformat(),
            "asset": "PETR4",
            "market": "b3",
            "entry_price": 100.0,
            "exit_price": 105.0,
            "volume": 10,
            "pnl": 50.0,
        },
        {
            "user_id": "uid-dashboard-1",
            "id": "op-2",
            "timestamp": datetime(2026, 3, 4, 15, 0, tzinfo=UTC).isoformat(),
            "asset": "BTCUSDT",
            "market": "cripto",
            "entry_price": 250000.0,
            "exit_price": 249000.0,
            "volume": 1,
            "pnl": -1000.0,
        },
        {
            "user_id": "uid-dashboard-1",
            "id": "op-3",
            "timestamp": datetime(2026, 3, 3, 15, 0, tzinfo=UTC).isoformat(),
            "asset": "VALE3",
            "market": "b3",
            "entry_price": 60.0,
            "exit_price": 62.0,
            "volume": 20,
            "pnl": 40.0,
        },
    ]
    service = DashboardService(db_client=_FakeDB(docs))

    data = service.get_history(
        uid="uid-dashboard-1",
        period="all",
        market="b3",
        asset="",
        page=1,
        page_size=1,
    )

    assert data["empty_state"] is False
    assert data["pagination"] == {"page": 1, "page_size": 1, "total": 2, "total_pages": 2}
    assert len(data["items"]) == 1
    assert data["items"][0]["asset"] == "PETR4"
    assert data["items"][0]["pnl_cents"] == 5000


def test_dashboard_service_history_is_user_scoped_and_empty_state() -> None:
    service = DashboardService(db_client=_FakeDB([]))
    data = service.get_history(
        uid="uid-dashboard-1",
        period="30d",
        market=None,
        asset=None,
        page=1,
        page_size=20,
    )

    assert data["empty_state"] is True
    assert data["items"] == []
    assert data["pagination"] == {"page": 1, "page_size": 20, "total": 0, "total_pages": 1}
