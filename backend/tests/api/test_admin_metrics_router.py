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


def _patch_auth(monkeypatch: pytest.MonkeyPatch, *, role: str = "admin") -> None:
    from app.core import security

    def _fake_verify_id_token(_: str, check_revoked: bool = True) -> dict:
        assert check_revoked is True
        return {
            "uid": "uid-admin-1",
            "email": "admin@example.com",
            "role": role,
            "subscription": "active",
            "must_change_password": False,
        }

    monkeypatch.setattr(security, "get_firebase_app", lambda: None)
    monkeypatch.setattr(security.auth, "verify_id_token", _fake_verify_id_token)


_SAMPLE_METRICS = {
    "mrr": {
        "current": 2990.0,
        "previous": 2691.0,
        "change_pct": 11.11,
        "series": [{"date": "2026-03-01", "value": 2990.0}],
    },
    "churn": {
        "current": 3.5,
        "previous": 4.0,
        "change_pct": -12.5,
        "series": [],
    },
    "active_subscribers": {
        "current": 10,
        "previous": 9,
        "change_pct": 11.11,
        "series": [{"date": "2026-03-01", "value": 10}],
    },
    "dau": {
        "current": 5,
        "previous": 4,
        "change_pct": 25.0,
        "series": [{"date": "2026-03-10", "value": 5}],
    },
    "mau": {
        "current": 8,
        "previous": 7,
        "change_pct": 14.29,
        "series": [{"date": "2026-03-10", "value": 8}],
    },
    "engagement": {
        "current": 62.5,
        "previous": 57.14,
        "change_pct": 9.38,
        "series": [{"date": "2026-03-10", "value": 62.5}],
    },
    "period": "30d",
}


class _DummyMetricsService:
    def get_metrics(self, period: str = "30d") -> dict:
        result = dict(_SAMPLE_METRICS)
        result["period"] = period
        return result


class _DummyAlertsService:
    def evaluate_alerts(self, data: dict) -> list:
        return []

    def save_triggered_alerts(self, alerts: list) -> None:
        pass


def test_metrics_requires_authentication(client: TestClient) -> None:
    response = client.get("/api/v1/admin/metrics")
    assert response.status_code == 401


def test_metrics_rejects_non_admin(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    _patch_auth(monkeypatch, role="trader")
    response = client.get("/api/v1/admin/metrics", headers=auth_headers)
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


def test_get_metrics_default_period(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import admin_metrics_router as module

    _patch_auth(monkeypatch, role="admin")
    monkeypatch.setattr(module, "get_metrics_service", lambda: _DummyMetricsService())
    monkeypatch.setattr(module, "get_alerts_service", lambda: _DummyAlertsService())

    resp = client.get("/api/v1/admin/metrics", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["period"] == "30d"
    assert "mrr" in data
    assert "churn" in data
    assert "active_subscribers" in data
    assert "dau" in data
    assert "mau" in data
    assert "engagement" in data
    assert data["mrr"]["current"] == 2990.0
    assert data["mrr"]["change_pct"] == 11.11


def test_get_metrics_with_period(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import admin_metrics_router as module

    _patch_auth(monkeypatch, role="admin")
    monkeypatch.setattr(module, "get_metrics_service", lambda: _DummyMetricsService())
    monkeypatch.setattr(module, "get_alerts_service", lambda: _DummyAlertsService())

    resp = client.get("/api/v1/admin/metrics?period=7d", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["period"] == "7d"


def test_get_metrics_invalid_period_defaults(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import admin_metrics_router as module

    _patch_auth(monkeypatch, role="admin")
    monkeypatch.setattr(module, "get_metrics_service", lambda: _DummyMetricsService())
    monkeypatch.setattr(module, "get_alerts_service", lambda: _DummyAlertsService())

    resp = client.get("/api/v1/admin/metrics?period=invalid", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["period"] == "30d"


def test_metrics_response_structure(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import admin_metrics_router as module

    _patch_auth(monkeypatch, role="admin")
    monkeypatch.setattr(module, "get_metrics_service", lambda: _DummyMetricsService())
    monkeypatch.setattr(module, "get_alerts_service", lambda: _DummyAlertsService())

    resp = client.get("/api/v1/admin/metrics", headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert "data" in body
    assert "meta" in body
    assert "request_id" in body["meta"]

    # Verify metric structure
    mrr = body["data"]["mrr"]
    assert "current" in mrr
    assert "previous" in mrr
    assert "change_pct" in mrr
    assert "series" in mrr
