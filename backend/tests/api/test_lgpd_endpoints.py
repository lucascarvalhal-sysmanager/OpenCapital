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


def _patch_auth(monkeypatch: pytest.MonkeyPatch, *, uid: str = "uid-1") -> None:
    from app.core import security

    def _fake_verify(token: str, check_revoked: bool = True) -> dict:
        assert check_revoked is True
        return {
            "uid": uid,
            "email": "trader@example.com",
            "role": "trader",
            "subscription": "active",
            "must_change_password": False,
        }

    monkeypatch.setattr(security, "get_firebase_app", lambda: None)
    monkeypatch.setattr(security.auth, "verify_id_token", _fake_verify)


# ── Fake Firestore helpers ──


class _FakeSnapshot:
    def __init__(self, data: dict | None = None, exists: bool = True):
        self._data = data or {}
        self.exists = exists
        self.id = "fake-doc-id"

    def to_dict(self) -> dict | None:
        return self._data if self.exists else None


class _FakeDocRef:
    def __init__(self, data: dict | None = None, exists: bool = True):
        self._data = data or {}
        self._exists = exists
        self.reference = self

    @property
    def parent(self):
        return self

    def get(self) -> _FakeSnapshot:
        return _FakeSnapshot(self._data, self._exists)

    def set(self, payload: dict, merge: bool = False) -> None:
        if merge:
            self._data.update(payload)
        else:
            self._data = dict(payload)
        self._exists = True

    def collection(self, name: str):
        return _FakeCollection()

    def document(self, doc_id: str = ""):
        return _FakeDocRef()


class _FakeQuery:
    def __init__(self, docs: list | None = None):
        self._docs = docs or []

    def where(self, *args, **kwargs):
        return self

    def stream(self):
        return iter(self._docs)


class _FakeCollection:
    def __init__(self, docs: list | None = None):
        self._docs = docs or []

    def document(self, doc_id: str = ""):
        return _FakeDocRef()

    def where(self, *args, **kwargs):
        return _FakeQuery(self._docs)

    def stream(self):
        return iter(self._docs)


class _FakeDB:
    def __init__(self, user_data: dict | None = None):
        self._user_data = user_data or {}

    def collection(self, name: str):
        if name == "users":
            doc = _FakeDocRef(self._user_data, exists=bool(self._user_data))
            coll = _FakeCollection()
            coll.document = lambda doc_id="": doc
            return coll
        return _FakeCollection()


# ── Revoke consent tests ──


class _DummyUserServiceRevoke:
    def revoke_lgpd_consent(self, *, uid: str, request_id: str) -> dict:
        return {
            "lgpd_consent": False,
            "lgpd_consent_revoked_at": "2026-03-12T00:00:00+00:00",
        }


def test_revoke_consent_requires_auth(client: TestClient) -> None:
    response = client.post("/api/v1/users/me/revoke-consent")
    assert response.status_code in (401, 403)


def test_revoke_consent_success(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import users_router as module

    _patch_auth(monkeypatch)
    monkeypatch.setattr(module, "get_user_service", lambda: _DummyUserServiceRevoke())

    resp = client.post("/api/v1/users/me/revoke-consent", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["lgpd_consent"] is False
    assert "lgpd_consent_revoked_at" in data


# ── Data export tests ──


class _DummyExportService:
    def export_user_data(self, *, uid: str, request_id: str) -> dict:
        return {
            "exported_at": "2026-03-12T00:00:00+00:00",
            "user_id": uid,
            "profile": {"user_name": "Test"},
            "subscriptions": [],
            "operations": [],
            "recommendations": [],
            "audit_logs": [],
        }


def test_data_export_requires_auth(client: TestClient) -> None:
    response = client.get("/api/v1/users/me/data-export")
    assert response.status_code == 401


def test_data_export_success(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import users_router as module

    _patch_auth(monkeypatch)
    monkeypatch.setattr(module, "get_data_export_service", lambda: _DummyExportService())

    resp = client.get("/api/v1/users/me/data-export", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["user_id"] == "uid-1"
    assert "profile" in data
    assert "operations" in data
    assert "recommendations" in data
    assert "audit_logs" in data
    assert "exported_at" in data


# ── Data deletion tests ──


class _DummyDeletionService:
    def request_deletion(self, *, uid: str, request_id: str) -> dict:
        return {
            "deletion_requested": True,
            "deletion_requested_at": "2026-03-12T00:00:00+00:00",
            "deletion_scheduled_at": "2026-04-11T00:00:00+00:00",
            "retention_days": 30,
        }


def test_data_deletion_requires_auth(client: TestClient) -> None:
    response = client.post("/api/v1/users/me/data-deletion")
    assert response.status_code in (401, 403)


def test_data_deletion_success(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import users_router as module

    _patch_auth(monkeypatch)
    monkeypatch.setattr(
        module, "get_data_deletion_service", lambda: _DummyDeletionService()
    )

    resp = client.post("/api/v1/users/me/data-deletion", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["deletion_requested"] is True
    assert data["retention_days"] == 30
    assert "deletion_scheduled_at" in data


# ── Unit tests for services ──


def test_revoke_consent_sets_fields() -> None:
    from app.services.user_service import UserService

    db = _FakeDB({"lgpd_consent": True, "lgpd_consent_at": "2026-01-01"})
    svc = UserService(db_client=db)
    result = svc.revoke_lgpd_consent(uid="uid-1", request_id="req-1")
    assert result["lgpd_consent"] is False
    assert "lgpd_consent_revoked_at" in result


def test_export_service_returns_all_sections() -> None:
    from app.services.data_export_service import DataExportService

    db = _FakeDB({"user_name": "Test", "email": "test@example.com"})
    svc = DataExportService(db_client=db)
    result = svc.export_user_data(uid="uid-1", request_id="req-1")
    assert "profile" in result
    assert "subscriptions" in result
    assert "operations" in result
    assert "recommendations" in result
    assert "audit_logs" in result
    assert result["user_id"] == "uid-1"


def test_profile_includes_lgpd_fields() -> None:
    from app.services.user_service import UserService

    db = _FakeDB({
        "lgpd_consent": True,
        "lgpd_consent_at": "2026-03-07T10:00:00",
        "lgpd_consent_version": "2026-03-07",
    })
    svc = UserService(db_client=db)
    result = svc.get_profile(uid="uid-1")
    assert result["lgpd_consent"] is True
    assert result["lgpd_consent_at"] == "2026-03-07T10:00:00"
    assert result["lgpd_consent_version"] == "2026-03-07"
