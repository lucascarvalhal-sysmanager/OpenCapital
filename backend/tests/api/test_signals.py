"""Tests for signals router endpoints."""
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    with patch("app.core.middleware.setup_logging"):
        from app.main import app
        return TestClient(app, raise_server_exceptions=False)


@pytest.fixture
def _mock_signal_service():
    mock_service = MagicMock()
    mock_service.get_all_signals.return_value = {
        "signals": {"PETR4": {"signal": {"decision": "compra"}}},
        "last_refresh": "2026-03-05T12:00:00",
        "count": 1,
    }
    mock_service.get_signal.side_effect = lambda s: (
        {"signal": {"decision": "compra"}} if s == "PETR4" else None
    )
    mock_service.refresh.return_value = {
        "refreshed_at": "2026-03-05T12:00:00",
        "symbols": ["PETR4"],
        "count": 1,
    }
    with patch("app.api.v1.signals_router.get_signal_service", return_value=mock_service):
        yield mock_service


class TestListSignals:
    def test_returns_all_signals(self, client, _mock_signal_service):
        resp = client.get("/api/v1/signals")
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["count"] == 1
        assert "PETR4" in data["signals"]

    def test_empty_cache(self, client, _mock_signal_service):
        _mock_signal_service.get_all_signals.return_value = {"signals": {}, "last_refresh": None, "count": 0}
        resp = client.get("/api/v1/signals")
        assert resp.status_code == 200
        assert resp.json()["data"]["count"] == 0


class TestGetSignal:
    def test_existing_symbol(self, client, _mock_signal_service):
        resp = client.get("/api/v1/signals/PETR4")
        assert resp.status_code == 200
        assert resp.json()["data"]["signal"]["decision"] == "compra"

    def test_missing_symbol(self, client, _mock_signal_service):
        resp = client.get("/api/v1/signals/XXXX9")
        assert resp.status_code == 404
        assert resp.json()["error"]["code"] == "SIGNAL_NOT_FOUND"


class TestRefreshSignals:
    def test_refresh_with_valid_secret(self, client, _mock_signal_service):
        with patch("app.api.v1.signals_router.get_settings") as mock_settings:
            mock_settings.return_value.signals_sync_secret = "test-secret"
            resp = client.post("/api/v1/signals/refresh", headers={"X-Sync-Secret": "test-secret"})
        assert resp.status_code == 200
        assert resp.json()["data"]["count"] == 1

    def test_refresh_without_secret_when_not_configured(self, client, _mock_signal_service):
        with patch("app.api.v1.signals_router.get_settings") as mock_settings:
            mock_settings.return_value.signals_sync_secret = None
            resp = client.post("/api/v1/signals/refresh")
        assert resp.status_code == 200

    def test_refresh_with_wrong_secret(self, client, _mock_signal_service):
        with patch("app.api.v1.signals_router.get_settings") as mock_settings:
            mock_settings.return_value.signals_sync_secret = "correct-secret"
            resp = client.post("/api/v1/signals/refresh", headers={"X-Sync-Secret": "wrong"})
        assert resp.status_code == 401
