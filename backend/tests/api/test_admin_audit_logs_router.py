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


class _DummyAdminAuditLogsService:
    def list_logs(self, **kwargs):
        return {
            "logs": [
                {
                    "id": "log-1",
                    "timestamp": "2026-03-07T10:00:00+00:00",
                    "agent_id": "agent-a",
                    "user_id": "user-1",
                    "request_id": "req-1",
                    "action": "agent.invoke",
                    "status": "success",
                }
            ],
            "pagination": {"page": kwargs["page"], "page_size": kwargs["page_size"], "total": 1, "total_pages": 1, "has_next": False},
            "filters": {"agent_id": kwargs.get("agent_id")},
            "updated_at": "2026-03-07T10:00:00+00:00",
        }


def test_admin_audit_logs_requires_authentication(client: TestClient) -> None:
    response = client.get("/api/v1/admin/audit-logs")
    assert response.status_code == 401


def test_admin_audit_logs_rejects_non_admin(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    _patch_auth(monkeypatch, role="trader")

    response = client.get("/api/v1/admin/audit-logs", headers=auth_headers)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


def test_admin_audit_logs_success(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import admin_audit_logs_router as module

    _patch_auth(monkeypatch, role="admin")
    monkeypatch.setattr(module, "get_admin_audit_logs_service", lambda: _DummyAdminAuditLogsService())

    response = client.get(
        "/api/v1/admin/audit-logs?page=1&page_size=10&agent_id=agent-a",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json()["data"]["logs"][0]["id"] == "log-1"
    assert response.json()["data"]["pagination"]["page_size"] == 10


def test_admin_audit_logs_passes_agent_slug_filter(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import admin_audit_logs_router as module

    _patch_auth(monkeypatch, role="admin")

    captured_kwargs: dict = {}

    class _CapturingService:
        def list_logs(self, **kwargs):
            captured_kwargs.update(kwargs)
            return {
                "logs": [],
                "pagination": {"page": 1, "page_size": 20, "total": 0, "total_pages": 1, "has_next": False},
                "filters": {"agent_slug": kwargs.get("agent_slug")},
                "updated_at": "2026-03-09T10:00:00+00:00",
            }

    monkeypatch.setattr(module, "get_admin_audit_logs_service", lambda: _CapturingService())

    response = client.get(
        "/api/v1/admin/audit-logs?agent_slug=image-analysis",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert captured_kwargs["agent_slug"] == "image-analysis"
