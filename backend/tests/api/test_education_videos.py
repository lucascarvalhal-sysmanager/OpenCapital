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
            "uid": "uid-videos-1",
            "email": "user@example.com",
            "role": role,
            "subscription": "active",
            "must_change_password": False,
        }

    monkeypatch.setattr(security, "get_firebase_app", lambda: None)
    monkeypatch.setattr(security.auth, "verify_id_token", _fake_verify_id_token)


class _DummyEducationService:
    def __init__(self) -> None:
        self.calls: list[dict[str, str]] = []

    def list_recorded_videos(self, *, uid: str) -> dict:
        self.calls.append({"uid": uid})
        return {
            "source_status": "ok",
            "updated_at": "2026-03-07T00:00:00+00:00",
            "videos": [
                {
                    "id": "video-1",
                    "title": "Introducao ao Swing",
                    "description": "Conteudo on-demand",
                    "category": "Basico",
                    "subject": "Swing Trade",
                    "thumbnail_url": "https://img/video-1.jpg",
                    "panda_video_id": "pv-1",
                    "embed_url": "https://player.pandavideo.com.br/embed/?v=pv-1",
                    "duration_seconds": 600,
                    "trader_level": "iniciante",
                    "is_available": True,
                }
            ],
        }


def test_education_videos_requires_authentication(client: TestClient) -> None:
    response = client.get("/api/v1/education/videos")
    assert response.status_code == 401


def test_education_videos_returns_success_wrapper(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import education_router as education_router_module

    _patch_auth(monkeypatch, role="trader")
    service = _DummyEducationService()
    monkeypatch.setattr(education_router_module, "get_education_service", lambda: service)

    response = client.get("/api/v1/education/videos", headers=auth_headers)

    assert response.status_code == 200
    payload = response.json()
    assert payload["data"]["source_status"] == "ok"
    assert payload["data"]["videos"][0]["id"] == "video-1"
    assert service.calls == [{"uid": "uid-videos-1"}]


def test_education_videos_rejects_non_trader_role(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    _patch_auth(monkeypatch, role="admin")

    response = client.get("/api/v1/education/videos", headers=auth_headers)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"
