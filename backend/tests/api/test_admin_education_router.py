from __future__ import annotations

import base64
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


class _DummyEducationService:
    def list_admin_live_classes(self):
        return {"classes": [{"id": "live-1", "title": "Aula"}], "updated_at": "2026-03-07T00:00:00+00:00"}

    def create_admin_live_class(self, *, payload, user_uid: str):
        return {"id": "live-1", **payload, "created_by": user_uid}

    def update_admin_live_class(self, *, class_id: str, payload, user_uid: str):
        return {"id": class_id, **payload, "updated_by": user_uid}

    def delete_admin_live_class(self, *, class_id: str):
        return None

    def list_admin_videos(self):
        return {"videos": [{"id": "video-1", "title": "Video"}], "updated_at": "2026-03-07T00:00:00+00:00"}

    def create_admin_video(self, *, payload, user_uid: str):
        return {"id": "video-1", **payload, "created_by": user_uid}

    def update_admin_video(self, *, video_id: str, payload, user_uid: str):
        return {"id": video_id, **payload, "updated_by": user_uid}

    def delete_admin_video(self, *, video_id: str):
        return None

    def list_admin_materials(self):
        return {"materials": [{"id": "material-1", "title": "Guia"}], "updated_at": "2026-03-07T00:00:00+00:00"}

    def create_admin_material(self, *, payload, upload_data, user_uid: str):
        return {"id": "material-1", **payload, **upload_data, "created_by": user_uid}

    def update_admin_material(self, *, material_id: str, payload, upload_data, user_uid: str):
        return {"id": material_id, **payload, "updated_by": user_uid, "upload_data": upload_data}

    def delete_admin_material(self, *, material_id: str):
        return {"id": material_id, "storage_path": "education/materials/guide.pdf"}


class _DummyFileService:
    def upload_material_file(self, *, file_bytes: bytes, file_name: str, content_type: str | None):
        assert file_bytes
        return {
            "storage_path": "education/materials/guide.pdf",
            "file_url": "gs://bucket/education/materials/guide.pdf",
            "file_type": "pdf",
            "file_size": len(file_bytes),
        }

    def delete_file(self, *, file_path: str):
        assert file_path == "education/materials/guide.pdf"
        return None


def test_admin_education_requires_authentication(client: TestClient) -> None:
    response = client.get("/api/v1/admin/education/live")
    assert response.status_code == 401


def test_admin_education_rejects_non_admin(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    _patch_auth(monkeypatch, role="trader")
    response = client.get("/api/v1/admin/education/live", headers=auth_headers)
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


def test_admin_education_live_list_success(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import admin_education_router as module

    _patch_auth(monkeypatch, role="admin")
    monkeypatch.setattr(module, "get_education_service", lambda: _DummyEducationService())

    response = client.get("/api/v1/admin/education/live", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["data"]["classes"][0]["id"] == "live-1"


def test_admin_education_material_create_success(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import admin_education_router as module

    _patch_auth(monkeypatch, role="admin")
    monkeypatch.setattr(module, "get_education_service", lambda: _DummyEducationService())
    monkeypatch.setattr(module, "get_file_service", lambda: _DummyFileService())

    response = client.post(
        "/api/v1/admin/education/materials",
        headers=auth_headers,
        json={
            "title": "Guia",
            "description": "Material basico",
            "category": "pdf",
            "trader_level": "iniciante",
            "is_active": True,
            "file_name": "guia.pdf",
            "file_content_type": "application/pdf",
            "file_content_base64": base64.b64encode(b"pdf-content").decode("utf-8"),
        },
    )

    assert response.status_code == 200
    payload = response.json()["data"]
    assert payload["id"] == "material-1"
    assert payload["file_type"] == "pdf"
