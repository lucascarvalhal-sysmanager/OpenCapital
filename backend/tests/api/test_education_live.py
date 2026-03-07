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
            "uid": "uid-education-1",
            "email": "user@example.com",
            "role": role,
            "subscription": "active",
            "must_change_password": False,
        }

    monkeypatch.setattr(security, "get_firebase_app", lambda: None)
    monkeypatch.setattr(security.auth, "verify_id_token", _fake_verify_id_token)


class _DummyEducationService:
    def __init__(self) -> None:
        self.calls: list[dict[str, str | None]] = []

    def list_live_classes(self, *, uid: str, week_start: str | None = None) -> dict:
        self.calls.append({"uid": uid, "week_start": week_start})
        return {
            "week_start": "2026-03-09",
            "week_end": "2026-03-15",
            "classes": [
                {
                    "id": "class-1",
                    "title": "Aula de Abertura",
                    "professor": "Ana",
                    "category": "bases",
                    "zoom_link": "https://zoom.us/j/1",
                    "scheduled_at": "2026-03-10T12:00:00+00:00",
                    "duration_minutes": 60,
                    "trader_level": "iniciante",
                    "is_past": False,
                    "is_live_now": False,
                }
            ],
        }


def test_education_live_requires_authentication(client: TestClient) -> None:
    response = client.get("/api/v1/education/live")
    assert response.status_code == 401


def test_education_live_returns_success_wrapper(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import education_router as education_router_module

    _patch_auth(monkeypatch, role="trader")
    service = _DummyEducationService()
    monkeypatch.setattr(education_router_module, "get_education_service", lambda: service)

    response = client.get("/api/v1/education/live?week_start=2026-03-09", headers=auth_headers)

    assert response.status_code == 200
    payload = response.json()
    assert payload["data"]["week_start"] == "2026-03-09"
    assert payload["data"]["classes"][0]["id"] == "class-1"
    assert service.calls == [{"uid": "uid-education-1", "week_start": "2026-03-09"}]


def test_education_live_rejects_non_trader_role(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    _patch_auth(monkeypatch, role="admin")

    response = client.get("/api/v1/education/live", headers=auth_headers)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"
