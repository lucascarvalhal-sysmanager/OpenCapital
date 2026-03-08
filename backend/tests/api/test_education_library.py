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
            "uid": "uid-library-1",
            "email": "user@example.com",
            "role": role,
            "subscription": "active",
            "must_change_password": False,
        }

    monkeypatch.setattr(security, "get_firebase_app", lambda: None)
    monkeypatch.setattr(security.auth, "verify_id_token", _fake_verify_id_token)


class _DummyEducationService:
    def __init__(self) -> None:
        self.list_calls: list[str] = []
        self.find_calls: list[tuple[str, str]] = []

    def list_library_materials(self, *, uid: str) -> dict:
        self.list_calls.append(uid)
        return {
            "materials": [
                {
                    "id": "material-1",
                    "title": "Guia PDF",
                    "description": "Material basico",
                    "category": "pdf",
                    "file_type": "pdf",
                    "file_size": 1024,
                    "trader_level": "iniciante",
                    "is_available": True,
                }
            ],
            "updated_at": "2026-03-07T00:00:00+00:00",
        }

    def get_library_material_by_id(self, *, uid: str, material_id: str):
        self.find_calls.append((uid, material_id))
        if material_id == "missing":
            return None
        return {
            "id": material_id,
            "title": "Guia PDF",
            "file_type": "pdf",
            "file_path": "library/guide.pdf",
        }


class _DummyFileService:
    def __init__(self) -> None:
        self.calls: list[dict[str, str | int]] = []

    def generate_signed_download_url(self, *, file_path: str, file_name: str, expires_in_minutes: int = 10) -> dict:
        self.calls.append(
            {
                "file_path": file_path,
                "file_name": file_name,
                "expires_in_minutes": expires_in_minutes,
            }
        )
        return {
            "download_url": "https://signed.example.com/guide.pdf",
            "expires_at": "2026-03-07T00:10:00+00:00",
        }


def test_education_library_requires_authentication(client: TestClient) -> None:
    response = client.get("/api/v1/education/library")
    assert response.status_code == 401


def test_education_library_returns_success_wrapper(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import education_router as education_router_module

    _patch_auth(monkeypatch, role="trader")
    service = _DummyEducationService()
    monkeypatch.setattr(education_router_module, "get_education_service", lambda: service)

    response = client.get("/api/v1/education/library", headers=auth_headers)

    assert response.status_code == 200
    payload = response.json()
    assert payload["data"]["materials"][0]["id"] == "material-1"
    assert service.list_calls == ["uid-library-1"]


def test_education_library_download_url_returns_signed_url(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import education_router as education_router_module

    _patch_auth(monkeypatch, role="trader")
    education_service = _DummyEducationService()
    file_service = _DummyFileService()
    monkeypatch.setattr(education_router_module, "get_education_service", lambda: education_service)
    monkeypatch.setattr(education_router_module, "get_file_service", lambda: file_service)

    response = client.post("/api/v1/education/library/material-1/download-url", headers=auth_headers)

    assert response.status_code == 200
    payload = response.json()
    assert payload["data"]["material_id"] == "material-1"
    assert payload["data"]["download_url"] == "https://signed.example.com/guide.pdf"
    assert file_service.calls == [
        {
            "file_path": "library/guide.pdf",
            "file_name": "Guia PDF",
            "expires_in_minutes": 10,
        }
    ]


def test_education_library_download_url_returns_not_found(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import education_router as education_router_module

    _patch_auth(monkeypatch, role="trader")
    education_service = _DummyEducationService()
    monkeypatch.setattr(education_router_module, "get_education_service", lambda: education_service)

    response = client.post("/api/v1/education/library/missing/download-url", headers=auth_headers)

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "MATERIAL_NOT_FOUND"


def test_education_library_rejects_non_trader_role(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    _patch_auth(monkeypatch, role="admin")

    response = client.get("/api/v1/education/library", headers=auth_headers)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"
