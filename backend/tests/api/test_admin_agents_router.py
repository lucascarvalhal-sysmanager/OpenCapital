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


_SAMPLE_AGENT = {
    "id": "agent-1",
    "name": "News IA",
    "slug": "news-ia",
    "tagline": "Analise de noticias",
    "description": "Agente para analise automatica de noticias financeiras",
    "features": ["Analise de sentimento"],
    "ctaText": "Iniciar conversa",
    "status": "active",
    "runtimeEndpoint": "https://news.run.app",
    "available": True,
    "createdAt": "2026-03-07T00:00:00+00:00",
    "updatedAt": "2026-03-07T00:00:00+00:00",
    "createdBy": "admin-1",
    "updatedBy": "admin-1",
}


class _DummyAdminAgentRegistryService:
    def __init__(self) -> None:
        self._agents = {"agent-1": dict(_SAMPLE_AGENT)}

    def list_agents(self):
        return {
            "agents": list(self._agents.values()),
            "updated_at": "2026-03-07T00:00:00+00:00",
        }

    def get_agent(self, *, agent_id: str):
        from app.core.exceptions import AppException

        agent = self._agents.get(agent_id)
        if not agent:
            raise AppException(code="AGENT_NOT_FOUND", detail="Agente nao encontrado", status_code=404)
        return {"agent": agent, "updated_at": "2026-03-07T00:00:00+00:00"}

    def create_agent(self, *, payload: dict, user_uid: str):
        new_agent = {
            "id": "agent-new",
            "name": payload.get("name", ""),
            "slug": payload.get("slug", ""),
            "tagline": payload.get("tagline", ""),
            "description": payload.get("description", ""),
            "features": payload.get("features", []),
            "ctaText": payload.get("cta_text", "Iniciar conversa"),
            "status": payload.get("status", "active"),
            "runtimeEndpoint": payload.get("runtime_endpoint", ""),
            "available": bool(payload.get("runtime_endpoint")),
            "createdBy": user_uid,
            "updatedBy": user_uid,
        }
        self._agents["agent-new"] = new_agent
        return new_agent

    def update_agent(self, *, agent_id: str, payload: dict, user_uid: str):
        from app.core.exceptions import AppException

        if agent_id not in self._agents:
            raise AppException(code="AGENT_NOT_FOUND", detail="Agente nao encontrado", status_code=404)
        agent = dict(self._agents[agent_id])
        agent["name"] = payload.get("name", agent["name"])
        agent["updatedBy"] = user_uid
        self._agents[agent_id] = agent
        return agent

    def delete_agent(self, *, agent_id: str):
        from app.core.exceptions import AppException

        if agent_id not in self._agents:
            raise AppException(code="AGENT_NOT_FOUND", detail="Agente nao encontrado", status_code=404)
        del self._agents[agent_id]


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


def test_list_agents(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import admin_agents_router as module

    _patch_auth(monkeypatch, role="admin")
    monkeypatch.setattr(module, "get_admin_agent_registry_service", lambda: _DummyAdminAgentRegistryService())

    resp = client.get("/api/v1/admin/agents", headers=auth_headers)
    assert resp.status_code == 200
    agents = resp.json()["data"]["agents"]
    assert len(agents) == 1
    assert agents[0]["name"] == "News IA"


def test_get_agent(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import admin_agents_router as module

    _patch_auth(monkeypatch, role="admin")
    monkeypatch.setattr(module, "get_admin_agent_registry_service", lambda: _DummyAdminAgentRegistryService())

    resp = client.get("/api/v1/admin/agents/agent-1", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["data"]["agent"]["slug"] == "news-ia"


def test_get_nonexistent_agent(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import admin_agents_router as module

    _patch_auth(monkeypatch, role="admin")
    monkeypatch.setattr(module, "get_admin_agent_registry_service", lambda: _DummyAdminAgentRegistryService())

    resp = client.get("/api/v1/admin/agents/nonexistent", headers=auth_headers)
    assert resp.status_code == 404


def test_create_agent(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import admin_agents_router as module

    _patch_auth(monkeypatch, role="admin")
    monkeypatch.setattr(module, "get_admin_agent_registry_service", lambda: _DummyAdminAgentRegistryService())

    resp = client.post(
        "/api/v1/admin/agents",
        headers=auth_headers,
        json={
            "name": "Chart IA",
            "slug": "chart-ia",
            "tagline": "Analise grafica",
            "description": "Agente para analise de graficos",
        },
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["name"] == "Chart IA"
    assert data["slug"] == "chart-ia"


def test_update_agent(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import admin_agents_router as module

    _patch_auth(monkeypatch, role="admin")
    monkeypatch.setattr(module, "get_admin_agent_registry_service", lambda: _DummyAdminAgentRegistryService())

    resp = client.patch(
        "/api/v1/admin/agents/agent-1",
        headers=auth_headers,
        json={
            "name": "News IA v2",
            "slug": "news-ia",
            "tagline": "Analise de noticias",
            "description": "Agente para analise automatica de noticias financeiras",
        },
    )
    assert resp.status_code == 200
    assert resp.json()["data"]["name"] == "News IA v2"


def test_delete_agent(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import admin_agents_router as module

    _patch_auth(monkeypatch, role="admin")
    monkeypatch.setattr(module, "get_admin_agent_registry_service", lambda: _DummyAdminAgentRegistryService())

    resp = client.delete("/api/v1/admin/agents/agent-1", headers=auth_headers)
    assert resp.status_code == 204
