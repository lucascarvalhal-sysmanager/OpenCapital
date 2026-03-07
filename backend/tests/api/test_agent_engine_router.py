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


class _DummyAgentService:
    def invoke_agent(
        self,
        *,
        agent_id: str,
        user_input: str,
        request_id: str | None = None,
        caller_uid: str | None = None,
    ):
        from app.core.exceptions import AppException

        if agent_id == "down":
            raise AppException(
                code="AGENT_ENGINE_UNAVAILABLE",
                detail="Agente temporariamente indisponivel",
                status_code=503,
            )
        return {
            "agent_id": agent_id,
            "status": "success",
            "duration_ms": 12,
            "result": {"output": f"ok:{user_input}:{caller_uid}:{request_id}"},
        }


def test_invoke_requires_authentication(client: TestClient) -> None:
    response = client.post(
        "/api/v1/agents/agent-1/invoke",
        headers={"Origin": "http://localhost:3000", "X-CSRF-Token": "csrf-token"},
        json={"input": "ping"},
    )
    assert response.status_code == 401


def test_invoke_rejects_non_trader(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    _patch_auth(monkeypatch, role="admin")

    response = client.post("/api/v1/agents/agent-1/invoke", headers=auth_headers, json={"input": "ping"})

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


def test_invoke_success(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import agent_engine_router as module

    _patch_auth(monkeypatch, role="trader")
    monkeypatch.setattr(module, "get_agent_service", lambda: _DummyAgentService())

    response = client.post("/api/v1/agents/agent-1/invoke", headers=auth_headers, json={"input": "ping"})

    assert response.status_code == 200
    assert response.json()["data"]["agent_id"] == "agent-1"
    assert response.json()["data"]["status"] == "success"


def test_invoke_unavailable_returns_503(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import agent_engine_router as module

    _patch_auth(monkeypatch, role="trader")
    monkeypatch.setattr(module, "get_agent_service", lambda: _DummyAgentService())

    response = client.post("/api/v1/agents/down/invoke", headers=auth_headers, json={"input": "ping"})

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "AGENT_ENGINE_UNAVAILABLE"
