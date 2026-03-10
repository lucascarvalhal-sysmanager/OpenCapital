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


_SAMPLE_USERS_RESPONSE = {
    "users": [
        {
            "uid": "u1",
            "email": "alex@test.com",
            "name": "Alex",
            "role": "trader",
            "trader_level": "iniciante",
            "subscription_status": "active",
            "is_active": True,
            "created_at": "2026-01-01T00:00:00+00:00",
            "updated_at": "2026-01-01T00:00:00+00:00",
            "xp": 0,
            "rank": "",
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


class _DummyUsersService:
    def list_users(self, **kwargs) -> dict:
        return dict(_SAMPLE_USERS_RESPONSE)

    def get_user(self, uid: str) -> dict:
        return _SAMPLE_USERS_RESPONSE["users"][0]

    def update_user_role(self, uid: str, new_role: str, *, admin_uid: str) -> dict:
        user = dict(_SAMPLE_USERS_RESPONSE["users"][0])
        user["role"] = new_role
        return user

    def toggle_user_status(self, uid: str, is_active: bool, *, admin_uid: str) -> dict:
        user = dict(_SAMPLE_USERS_RESPONSE["users"][0])
        user["is_active"] = is_active
        return user


def test_list_users_requires_authentication(client: TestClient) -> None:
    response = client.get("/api/v1/admin/users")
    assert response.status_code == 401


def test_list_users_rejects_non_admin(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    _patch_auth(monkeypatch, role="trader")
    response = client.get("/api/v1/admin/users", headers=auth_headers)
    assert response.status_code == 403


def test_list_users_success(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import admin_users_router as module

    _patch_auth(monkeypatch, role="admin")
    monkeypatch.setattr(module, "get_admin_users_service", lambda: _DummyUsersService())

    resp = client.get("/api/v1/admin/users", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert "users" in data
    assert "pagination" in data
    assert data["pagination"]["total"] == 1


def test_list_users_with_filters(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import admin_users_router as module

    _patch_auth(monkeypatch, role="admin")
    monkeypatch.setattr(module, "get_admin_users_service", lambda: _DummyUsersService())

    resp = client.get(
        "/api/v1/admin/users?role=trader&level=iniciante&status=active&search=alex",
        headers=auth_headers,
    )
    assert resp.status_code == 200


def test_get_user_detail(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import admin_users_router as module

    _patch_auth(monkeypatch, role="admin")
    monkeypatch.setattr(module, "get_admin_users_service", lambda: _DummyUsersService())

    resp = client.get("/api/v1/admin/users/u1", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["uid"] == "u1"


def test_update_role(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import admin_users_router as module

    _patch_auth(monkeypatch, role="admin")
    monkeypatch.setattr(module, "get_admin_users_service", lambda: _DummyUsersService())

    resp = client.patch(
        "/api/v1/admin/users/u1/role",
        json={"role": "admin"},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["role"] == "admin"


def test_update_status(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import admin_users_router as module

    _patch_auth(monkeypatch, role="admin")
    monkeypatch.setattr(module, "get_admin_users_service", lambda: _DummyUsersService())

    resp = client.patch(
        "/api/v1/admin/users/u1/status",
        json={"is_active": False},
        headers=auth_headers,
    )
    assert resp.status_code == 200


def test_response_structure(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import admin_users_router as module

    _patch_auth(monkeypatch, role="admin")
    monkeypatch.setattr(module, "get_admin_users_service", lambda: _DummyUsersService())

    resp = client.get("/api/v1/admin/users", headers=auth_headers)
    body = resp.json()
    assert "data" in body
    assert "meta" in body
    assert "request_id" in body["meta"]
