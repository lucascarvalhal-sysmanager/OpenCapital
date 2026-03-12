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


_SAMPLE_ALERTS_DATA = {
    "alerts": [
        {
            "id": "alert-1",
            "metric_key": "churn",
            "severity": "critical",
            "current_value": 6.5,
            "threshold_value": 5.0,
            "operator": "gt",
            "message": "Churn acima de 5%",
            "triggered_at": "2026-03-11T10:00:00",
            "status": "active",
            "acknowledged_by": None,
            "acknowledged_at": None,
        }
    ],
    "pagination": {
        "page": 1,
        "page_size": 20,
        "total": 1,
        "total_pages": 1,
        "has_next": False,
    },
}

_SAMPLE_THRESHOLDS = {
    "churn": {"operator": "gt", "value": 5.0, "severity": "critical", "enabled": True},
    "engagement": {"operator": "lt", "value": 40.0, "severity": "warning", "enabled": True},
}


class _DummyAlertsService:
    def list_alerts(self, page=1, page_size=20, status_filter="all"):
        return _SAMPLE_ALERTS_DATA

    def acknowledge_alert(self, alert_id, admin_uid):
        if alert_id == "not-found":
            return None
        return {
            "id": alert_id,
            "metric_key": "churn",
            "severity": "critical",
            "status": "acknowledged",
            "acknowledged_by": admin_uid,
            "acknowledged_at": "2026-03-11T12:00:00",
        }

    def get_thresholds(self):
        return _SAMPLE_THRESHOLDS

    def update_thresholds(self, thresholds):
        return thresholds

    def count_active_alerts(self):
        return 1


def test_alerts_requires_authentication(client: TestClient) -> None:
    response = client.get("/api/v1/admin/alerts")
    assert response.status_code == 401


def test_alerts_rejects_non_admin(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    _patch_auth(monkeypatch, role="trader")
    response = client.get("/api/v1/admin/alerts", headers=auth_headers)
    assert response.status_code == 403


def test_list_alerts(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import admin_alerts_router as module

    _patch_auth(monkeypatch, role="admin")
    monkeypatch.setattr(module, "get_alerts_service", lambda: _DummyAlertsService())

    resp = client.get("/api/v1/admin/alerts", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert "alerts" in data
    assert "pagination" in data
    assert len(data["alerts"]) == 1
    assert data["alerts"][0]["metric_key"] == "churn"


def test_acknowledge_alert(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import admin_alerts_router as module

    _patch_auth(monkeypatch, role="admin")
    monkeypatch.setattr(module, "get_alerts_service", lambda: _DummyAlertsService())

    resp = client.patch("/api/v1/admin/alerts/alert-1/acknowledge", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["status"] == "acknowledged"
    assert data["acknowledged_by"] == "uid-admin-1"


def test_acknowledge_nonexistent_alert(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import admin_alerts_router as module

    _patch_auth(monkeypatch, role="admin")
    monkeypatch.setattr(module, "get_alerts_service", lambda: _DummyAlertsService())

    resp = client.patch("/api/v1/admin/alerts/not-found/acknowledge", headers=auth_headers)
    assert resp.status_code == 404


def test_get_alert_config(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import admin_alerts_router as module

    _patch_auth(monkeypatch, role="admin")
    monkeypatch.setattr(module, "get_alerts_service", lambda: _DummyAlertsService())

    resp = client.get("/api/v1/admin/alerts/config", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert "thresholds" in data
    assert "churn" in data["thresholds"]


def test_update_alert_config(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import admin_alerts_router as module

    _patch_auth(monkeypatch, role="admin")
    monkeypatch.setattr(module, "get_alerts_service", lambda: _DummyAlertsService())

    payload = {
        "thresholds": {
            "churn": {"operator": "gt", "value": 8.0, "severity": "critical", "enabled": True},
        }
    }
    resp = client.put("/api/v1/admin/alerts/config", json=payload, headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert "thresholds" in data


def test_active_alert_count(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import admin_alerts_router as module

    _patch_auth(monkeypatch, role="admin")
    monkeypatch.setattr(module, "get_alerts_service", lambda: _DummyAlertsService())

    resp = client.get("/api/v1/admin/alerts/count", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["active_count"] == 1


def test_metrics_includes_alerts(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import admin_metrics_router as module

    _patch_auth(monkeypatch, role="admin")

    class _DummyMetrics:
        def get_metrics(self, period="30d"):
            return {
                "mrr": {"current": 1000, "previous": 900, "change_pct": 11.0, "series": []},
                "churn": {"current": 6.5, "previous": 4.0, "change_pct": 62.5, "series": []},
                "active_subscribers": {"current": 10, "previous": 9, "change_pct": 11.0, "series": []},
                "dau": {"current": 5, "previous": 4, "change_pct": 25.0, "series": []},
                "mau": {"current": 8, "previous": 7, "change_pct": 14.0, "series": []},
                "engagement": {"current": 55.0, "previous": 50.0, "change_pct": 10.0, "series": []},
                "period": period,
            }

    class _DummyAlertsSvc:
        def evaluate_alerts(self, metrics):
            return [{"metric_key": "churn", "severity": "critical", "current_value": 6.5,
                      "threshold_value": 5.0, "operator": "gt", "message": "Churn alto"}]
        def save_triggered_alerts(self, alerts):
            pass

    monkeypatch.setattr(module, "get_metrics_service", lambda: _DummyMetrics())
    monkeypatch.setattr(module, "get_alerts_service", lambda: _DummyAlertsSvc())

    resp = client.get("/api/v1/admin/metrics", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert "alerts" in data
    assert len(data["alerts"]) == 1
    assert data["alerts"][0]["metric_key"] == "churn"
