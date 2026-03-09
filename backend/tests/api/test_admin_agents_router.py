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


class _DummyAdminAgentRegistryService:
    def __init__(self) -> None:
        self._items = {
            "agent-1": {
                "id": "agent-1",
                "name": "Scalper IA",
                "description": "desc",
                "type": "scalper",
                "markets": ["B3"],
                "status": "active",
                "runtime_endpoint": "https://agent-scalper.run.app",
                "interaction_mode": "conversation",
                "transport_mode": "request_response",
                "result_mode": "markdown",
                "renderer_key": None,
                "supports_session": True,
                "input_schema": None,
                "config": {"risk": "low"},
                "created_at": "2026-03-07T00:00:00+00:00",
                "updated_at": "2026-03-07T00:00:00+00:00",
                "created_by": "admin-1",
            }
        }

    def list_agents(self):
        return {
            "agents": list(self._items.values()),
            "updated_at": "2026-03-07T00:00:00+00:00",
        }

    def get_agent(self, *, agent_id: str):
        from app.core.exceptions import AppException

        item = self._items.get(agent_id)
        if not item:
            raise AppException(code="AGENT_NOT_FOUND", detail="Agente nao encontrado", status_code=404)
        return {"agent": item, "updated_at": "2026-03-07T00:00:00+00:00"}

    def create_agent(self, *, payload, user_uid: str):
        created = {"id": "agent-2", **payload, "created_by": user_uid, "updated_by": user_uid}
        return created

    def update_agent(self, *, agent_id: str, payload, user_uid: str):
        return {"id": agent_id, **payload, "updated_by": user_uid}

    def delete_agent(self, *, agent_id: str):
        return None


def test_admin_agents_requires_authentication(client: TestClient) -> None:
    response = client.get("/api/v1/admin/agents")
    assert response.status_code == 401


def test_admin_agents_rejects_non_admin(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    _patch_auth(monkeypatch, role="trader")

    response = client.get("/api/v1/admin/agents", headers=auth_headers)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


def test_admin_agents_crud_routes(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import admin_agents_router as module

    _patch_auth(monkeypatch, role="admin")
    monkeypatch.setattr(module, "get_admin_agent_registry_service", lambda: _DummyAdminAgentRegistryService())

    payload = {
        "name": "Novo Agente",
        "description": "desc",
        "type": "swing",
        "markets": ["indice"],
        "status": "active",
        "runtime_endpoint": "https://agent-swing.run.app",
        "interaction_mode": "action",
        "transport_mode": "request_response",
        "result_mode": "structured_json",
        "renderer_key": "swing-card",
        "supports_session": False,
        "input_schema": {"type": "object"},
        "config": {"risk": "medium"},
    }

    list_resp = client.get("/api/v1/admin/agents", headers=auth_headers)
    assert list_resp.status_code == 200
    assert list_resp.json()["data"]["agents"][0]["id"] == "agent-1"

    get_resp = client.get("/api/v1/admin/agents/agent-1", headers=auth_headers)
    assert get_resp.status_code == 200
    assert get_resp.json()["data"]["agent"]["id"] == "agent-1"

    create_resp = client.post("/api/v1/admin/agents", headers=auth_headers, json=payload)
    assert create_resp.status_code == 200
    data = create_resp.json()["data"]
    assert data["id"] == "agent-2"
    assert data["interaction_mode"] == "action"
    assert data["runtime_endpoint"] == "https://agent-swing.run.app"

    patch_resp = client.patch("/api/v1/admin/agents/agent-1", headers=auth_headers, json=payload)
    assert patch_resp.status_code == 200
    assert patch_resp.json()["data"]["id"] == "agent-1"

    delete_resp = client.delete("/api/v1/admin/agents/agent-1", headers=auth_headers)
    assert delete_resp.status_code == 204
