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


class _DummyAgentRegistryService:
    def list_agents(self, *, market: str | None = None, agent_type: str | None = None):
        if market == "forex":
            from app.core.exceptions import AppException

            raise AppException(
                code="VALIDATION_ERROR",
                detail="Mercado invalido. Use B3, indice ou cripto",
                status_code=400,
                field="market",
            )
        return {
            "agents": [
                {
                    "id": "agent-1",
                    "name": "News IA",
                    "description": "Noticias",
                    "type": "news",
                    "markets": ["B3"],
                    "status": "active",
                }
            ],
            "filters": {"market": market, "type": agent_type},
            "updated_at": "2026-03-07T00:00:00+00:00",
        }

    def get_agent(self, *, agent_id: str):
        if agent_id == "missing":
            from app.core.exceptions import AppException

            raise AppException(code="AGENT_NOT_FOUND", detail="Agente nao encontrado", status_code=404)
        return {
            "agent": {
                "id": agent_id,
                "name": "News IA",
                "description": "Noticias",
                "type": "news",
                "markets": ["B3"],
                "status": "active",
                "config": {"safe": "ok"},
            },
            "updated_at": "2026-03-07T00:00:00+00:00",
        }


def test_agents_requires_authentication(client: TestClient) -> None:
    response = client.get("/api/v1/agents")
    assert response.status_code == 401


def test_agents_rejects_non_trader(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    _patch_auth(monkeypatch, role="admin")

    response = client.get("/api/v1/agents", headers=auth_headers)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


def test_agents_list_success(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import agents_router as module

    _patch_auth(monkeypatch)
    monkeypatch.setattr(module, "get_agent_registry_service", lambda: _DummyAgentRegistryService())

    response = client.get("/api/v1/agents?market=B3&type=news", headers=auth_headers)

    assert response.status_code == 200
    payload = response.json()
    assert payload["data"]["agents"][0]["id"] == "agent-1"
    assert payload["data"]["filters"] == {"market": "B3", "type": "news"}


def test_agent_detail_not_found(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import agents_router as module

    _patch_auth(monkeypatch)
    monkeypatch.setattr(module, "get_agent_registry_service", lambda: _DummyAgentRegistryService())

    response = client.get("/api/v1/agents/missing", headers=auth_headers)

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "AGENT_NOT_FOUND"


def test_agents_invalid_market_returns_400(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import agents_router as module

    _patch_auth(monkeypatch)
    monkeypatch.setattr(module, "get_agent_registry_service", lambda: _DummyAgentRegistryService())

    response = client.get("/api/v1/agents?market=forex", headers=auth_headers)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
