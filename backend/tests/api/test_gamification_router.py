"""Tests for gamification router endpoints."""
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


def _patch_auth(monkeypatch: pytest.MonkeyPatch, *, role: str = "trader") -> None:
    from app.core import security

    def _fake_verify_id_token(_: str, check_revoked: bool = True) -> dict:
        assert check_revoked is True
        return {
            "uid": "uid-trader-1",
            "email": "trader@example.com",
            "role": role,
            "subscription": "active",
            "must_change_password": False,
        }

    monkeypatch.setattr(security, "get_firebase_app", lambda: None)
    monkeypatch.setattr(security.auth, "verify_id_token", _fake_verify_id_token)


class _DummyGamificationService:
    def get_profile(self, *, user_id: str):
        return {
            "xp": 150,
            "rank": "Analista",
            "next_rank_threshold": 500,
            "xp_to_next_rank": 350,
            "rank_progress_pct": 12.5,
        }

    def list_xp_events(self, *, user_id: str, page_size: int = 20, start_after: str | None = None):
        return {
            "items": [
                {"id": "ev-1", "source": "platform", "action": "daily_login", "xp_amount": 10, "timestamp": "2026-03-10T10:00:00Z"}
            ],
            "page_size": page_size,
            "has_next": False,
        }

    def _load_rank_config(self):
        return None

    def check_streak(self, *, user_id: str):
        return {"streak": 3, "streak_updated": True, "streak_last_date": "2026-03-10"}

    def list_missions(self, *, mission_type: str | None = None, user_id: str | None = None):
        return [
            {"id": "m-1", "title": "Login diario", "xp_reward": 10, "type": "daily", "is_active": True,
             "progress": {"completed": False, "completed_at": None, "xp_earned": 0}},
        ]

    def complete_mission(self, *, user_id: str, mission_id: str):
        return {"already_completed": False, "mission_id": mission_id, "xp_earned": 10, "xp_result": {"xp_total": 60}}

    def list_all_missions(self):
        return [
            {"id": "m-1", "title": "Login diario", "xp_reward": 10, "type": "daily", "is_active": True},
            {"id": "m-2", "title": "Inativa", "xp_reward": 5, "type": "daily", "is_active": False},
        ]

    def create_mission(self, *, payload, user_uid):
        return {"id": "m-new", "title": payload.get("title", ""), "xp_reward": payload.get("xp_reward", 0)}

    def update_mission(self, *, mission_id, payload, user_uid):
        return {"id": mission_id, "title": payload.get("title", "Updated")}

    def delete_mission(self, *, mission_id):
        pass

    def get_leaderboard(self, *, period_type: str = "weekly", user_id: str | None = None):
        return {
            "period": "weekly-2026-W11",
            "rankings": [
                {"user_id": "u-1", "display_name": "Alice", "xp": 200, "rank": "Analista", "position": 1},
            ],
            "updated_at": "2026-03-10T10:00:00Z",
            "my_position": {"position": 5, "xp": 50, "rank": "Trader"} if user_id else None,
        }

    def recalculate_leaderboard(self, *, period_type: str = "weekly"):
        return {
            "period": "weekly-2026-W11",
            "entries_count": 10,
            "rankings": [{"user_id": "u-1", "display_name": "Alice", "xp": 200, "rank": "Analista", "position": 1}],
        }


# ─── /api/v1/gamification/me ───


def test_gamification_me_requires_auth(client: TestClient) -> None:
    resp = client.get("/api/v1/gamification/me")
    assert resp.status_code == 401


def test_gamification_me_rejects_non_trader(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    _patch_auth(monkeypatch, role="operador")
    resp = client.get("/api/v1/gamification/me", headers=auth_headers)
    assert resp.status_code == 403


def test_gamification_me_returns_profile(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import gamification_router as module

    _patch_auth(monkeypatch, role="trader")
    monkeypatch.setattr(module, "get_gamification_service", lambda: _DummyGamificationService())

    resp = client.get("/api/v1/gamification/me", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["xp"] == 150
    assert data["rank"] == "Analista"
    assert data["xp_to_next_rank"] == 350


# ─── /api/v1/gamification/me/xp-events ───


def test_xp_events_returns_list(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import gamification_router as module

    _patch_auth(monkeypatch, role="trader")
    monkeypatch.setattr(module, "get_gamification_service", lambda: _DummyGamificationService())

    resp = client.get("/api/v1/gamification/me/xp-events", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert len(data["items"]) == 1
    assert data["items"][0]["source"] == "platform"
    assert data["has_next"] is False


# ─── /api/v1/admin/gamification/rank-config ───


def test_admin_rank_config_requires_admin(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    _patch_auth(monkeypatch, role="trader")
    resp = client.get("/api/v1/admin/gamification/rank-config", headers=auth_headers)
    assert resp.status_code == 403


class _DummyGamificationServiceForAdmin:
    class _FakeDB:
        class _FakeCol:
            class _FakeDoc:
                exists = True
                def to_dict(self):
                    return {"thresholds": {"Trader": 0, "Analista": 100}, "updated_by": "admin-1"}
                def get(self):
                    return self
                def set(self, data, **kw):
                    pass
            def document(self, doc_id=None):
                return self._FakeDoc()
        def collection(self, name):
            return self._FakeCol()

    db = _FakeDB()

    def _load_rank_config(self):
        return {"Trader": 0, "Analista": 100}


def test_admin_get_rank_config(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import admin_gamification_router as module

    _patch_auth(monkeypatch, role="admin")
    monkeypatch.setattr(module, "get_gamification_service", lambda: _DummyGamificationServiceForAdmin())

    resp = client.get("/api/v1/admin/gamification/rank-config", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert "thresholds" in data
    assert data["thresholds"]["Trader"] == 0


def test_admin_update_rank_config(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import admin_gamification_router as module

    _patch_auth(monkeypatch, role="admin")
    monkeypatch.setattr(module, "get_gamification_service", lambda: _DummyGamificationServiceForAdmin())

    resp = client.put(
        "/api/v1/admin/gamification/rank-config",
        headers=auth_headers,
        json={"thresholds": {"Trader": 0, "Analista": 200, "Estrategista": 1000, "Mestre": 5000}},
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["thresholds"]["Analista"] == 200


# ─── /api/v1/gamification/check-streak ───


def test_check_streak(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import gamification_router as module

    _patch_auth(monkeypatch, role="trader")
    monkeypatch.setattr(module, "get_gamification_service", lambda: _DummyGamificationService())

    resp = client.post("/api/v1/gamification/check-streak", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["streak"] == 3
    assert data["streak_updated"] is True


# ─── /api/v1/gamification/missions ───


def test_list_missions(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import gamification_router as module

    _patch_auth(monkeypatch, role="trader")
    monkeypatch.setattr(module, "get_gamification_service", lambda: _DummyGamificationService())

    resp = client.get("/api/v1/gamification/missions?type=daily", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert len(data) == 1
    assert data[0]["title"] == "Login diario"


def test_complete_mission(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import gamification_router as module

    _patch_auth(monkeypatch, role="trader")
    monkeypatch.setattr(module, "get_gamification_service", lambda: _DummyGamificationService())

    resp = client.post("/api/v1/gamification/missions/m-1/complete", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["already_completed"] is False
    assert data["xp_earned"] == 10


# ─── /api/v1/admin/gamification/missions ───


def test_admin_list_missions(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import admin_gamification_router as module

    _patch_auth(monkeypatch, role="admin")
    monkeypatch.setattr(module, "get_gamification_service", lambda: _DummyGamificationService())

    resp = client.get("/api/v1/admin/gamification/missions", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert len(data) == 2


def test_admin_create_mission(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import admin_gamification_router as module

    _patch_auth(monkeypatch, role="admin")
    monkeypatch.setattr(module, "get_gamification_service", lambda: _DummyGamificationService())

    resp = client.post(
        "/api/v1/admin/gamification/missions",
        headers=auth_headers,
        json={"title": "New Mission", "xpReward": 15, "type": "daily"},
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["title"] == "New Mission"


def test_admin_update_mission(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import admin_gamification_router as module

    _patch_auth(monkeypatch, role="admin")
    monkeypatch.setattr(module, "get_gamification_service", lambda: _DummyGamificationService())

    resp = client.patch(
        "/api/v1/admin/gamification/missions/m-1",
        headers=auth_headers,
        json={"title": "Updated Mission"},
    )
    assert resp.status_code == 200


def test_admin_delete_mission(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import admin_gamification_router as module

    _patch_auth(monkeypatch, role="admin")
    monkeypatch.setattr(module, "get_gamification_service", lambda: _DummyGamificationService())

    resp = client.delete("/api/v1/admin/gamification/missions/m-1", headers=auth_headers)
    assert resp.status_code == 204


# ─── /api/v1/gamification/leaderboard ───


def test_leaderboard_returns_rankings(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import gamification_router as module

    _patch_auth(monkeypatch, role="trader")
    monkeypatch.setattr(module, "get_gamification_service", lambda: _DummyGamificationService())

    resp = client.get("/api/v1/gamification/leaderboard?period=weekly", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["period"] == "weekly-2026-W11"
    assert len(data["rankings"]) == 1
    assert data["my_position"] is not None
    assert data["my_position"]["position"] == 5


def test_leaderboard_requires_auth(client: TestClient) -> None:
    resp = client.get("/api/v1/gamification/leaderboard")
    assert resp.status_code == 401


# ─── /api/v1/admin/gamification/leaderboard/recalculate ───


def test_admin_recalculate_leaderboard(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import admin_gamification_router as module

    _patch_auth(monkeypatch, role="admin")
    monkeypatch.setattr(module, "get_gamification_service", lambda: _DummyGamificationService())

    resp = client.post("/api/v1/admin/gamification/leaderboard/recalculate", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["entries_count"] == 10
    assert data["period"] == "weekly-2026-W11"


def test_admin_recalculate_requires_admin(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    _patch_auth(monkeypatch, role="trader")
    resp = client.post("/api/v1/admin/gamification/leaderboard/recalculate", headers=auth_headers)
    assert resp.status_code == 403
