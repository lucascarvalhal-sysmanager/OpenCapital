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
    async def invoke_agent(
        self,
        *,
        agent_id: str,
        user_input: str,
        session_id: str | None = None,
        request_id: str | None = None,
        caller_uid: str | None = None,
        extra_metadata: dict | None = None,
    ):
        from app.core.exceptions import AppException

        if agent_id == "down":
            raise AppException(
                code="AGENT_RUNTIME_UNAVAILABLE",
                detail="Agente temporariamente indisponivel",
                status_code=503,
            )
        return {
            "agent_id": agent_id,
            "status": "success",
            "duration_ms": 12,
            "result": {"output": f"ok:{user_input}:{caller_uid}:{request_id}"},
            "recommendation_id": "rec-1",
            "session_id": session_id,
        }

    async def create_session(
        self,
        *,
        agent_id: str,
        caller_uid: str,
        user_role: str,
        subscription: str | None,
        state_overrides: dict | None = None,
        conversation_purpose: str | None = None,
    ):
        return {
            "session_id": "1234567890",
            "agent_id": agent_id,
            "user_id": caller_uid,
            "name": "Nova conversa",
            "created": True,
            "status": "active",
        }

    async def list_sessions(self, *, agent_id: str, caller_uid: str):
        return {
            "agent_id": agent_id,
            "user_id": caller_uid,
            "sessions": [
                {
                    "session_id": f"{caller_uid}__{agent_id}__abc123",
                    "name": "Carteira de dividendos",
                    "user_id": caller_uid,
                    "last_update_time": 1709000000.0,
                    "status": "active",
                }
            ],
        }

    async def delete_session(self, *, agent_id: str, session_id: str, caller_uid: str):
        return {
            "session_id": session_id,
            "agent_id": agent_id,
            "user_id": caller_uid,
            "deleted": True,
        }

    def generate_session_title(
        self,
        *,
        agent_id: str,
        session_id: str,
        caller_uid: str,
        user_message: str,
        agent_response: str,
    ):
        return {
            "session_id": session_id,
            "agent_id": agent_id,
            "name": "Analise de carteira",
        }

    def submit_feedback(
        self,
        *,
        agent_id: str,
        recommendation_id: str,
        rating: int,
        comment: str | None,
        request_id: str | None = None,
        caller_uid: str | None = None,
    ):
        from app.core.exceptions import AppException

        if recommendation_id == "missing":
            raise AppException(
                code="RECOMMENDATION_NOT_FOUND",
                detail="Recomendacao nao encontrada",
                status_code=404,
            )
        return {
            "recommendation_id": recommendation_id,
            "agent_id": agent_id,
            "feedback": {"rating": rating, "comment": comment or ""},
            "status": "saved",
            "request_id": request_id,
            "user_id": caller_uid,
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
    from app.api.v1 import agent_runtime_router as module

    _patch_auth(monkeypatch, role="trader")
    monkeypatch.setattr(module, "get_agent_service", lambda: _DummyAgentService())

    response = client.post(
        "/api/v1/agents/agent-1/invoke",
        headers=auth_headers,
        json={"input": "ping", "session_id": "uid-trader-1__agent-1"},
    )

    assert response.status_code == 200
    assert response.json()["data"]["agent_id"] == "agent-1"
    assert response.json()["data"]["status"] == "success"
    assert response.json()["data"]["session_id"] == "uid-trader-1__agent-1"


def test_invoke_unavailable_returns_503(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import agent_runtime_router as module

    _patch_auth(monkeypatch, role="trader")
    monkeypatch.setattr(module, "get_agent_service", lambda: _DummyAgentService())

    response = client.post("/api/v1/agents/down/invoke", headers=auth_headers, json={"input": "ping"})

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "AGENT_RUNTIME_UNAVAILABLE"


def test_feedback_success(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import agent_runtime_router as module

    _patch_auth(monkeypatch, role="trader")
    monkeypatch.setattr(module, "get_agent_service", lambda: _DummyAgentService())

    response = client.post(
        "/api/v1/agents/agent-1/feedback",
        headers=auth_headers,
        json={
            "recommendation_id": "rec-1",
            "rating": 5,
            "comment": "Excelente recomendacao",
        },
    )

    assert response.status_code == 200
    assert response.json()["data"]["status"] == "saved"
    assert response.json()["data"]["recommendation_id"] == "rec-1"


def test_feedback_not_found_returns_404(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import agent_runtime_router as module

    _patch_auth(monkeypatch, role="trader")
    monkeypatch.setattr(module, "get_agent_service", lambda: _DummyAgentService())

    response = client.post(
        "/api/v1/agents/agent-1/feedback",
        headers=auth_headers,
        json={
            "recommendation_id": "missing",
            "rating": 3,
            "comment": "ok",
        },
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "RECOMMENDATION_NOT_FOUND"


def test_create_session_success(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import agent_runtime_router as module

    _patch_auth(monkeypatch, role="trader")
    monkeypatch.setattr(module, "get_agent_service", lambda: _DummyAgentService())

    response = client.post(
        "/api/v1/agents/agent-1/sessions",
        headers=auth_headers,
        json={"state": {"market": "B3", "asset": "PETR4"}, "conversation_purpose": "Day trade"},
    )

    assert response.status_code == 200
    assert response.json()["data"]["session_id"] == "1234567890"
    assert response.json()["data"]["name"] == "Nova conversa"


def test_list_sessions_success(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import agent_runtime_router as module

    _patch_auth(monkeypatch, role="trader")
    monkeypatch.setattr(module, "get_agent_service", lambda: _DummyAgentService())

    response = client.get("/api/v1/agents/agent-1/sessions", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["data"]["sessions"][0]["name"] == "Carteira de dividendos"


def test_delete_session_success(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import agent_runtime_router as module

    _patch_auth(monkeypatch, role="trader")
    monkeypatch.setattr(module, "get_agent_service", lambda: _DummyAgentService())

    response = client.delete("/api/v1/agents/agent-1/sessions/uid-trader-1__agent-1__abc123", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["data"]["deleted"] is True


def test_generate_session_title_success(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import agent_runtime_router as module

    _patch_auth(monkeypatch, role="trader")
    monkeypatch.setattr(module, "get_agent_service", lambda: _DummyAgentService())

    response = client.post(
        "/api/v1/agents/agent-1/sessions/uid-trader-1__agent-1__abc123/generate-title",
        headers=auth_headers,
        json={"user_message": "Quero analisar minha carteira", "agent_response": "Vou analisar sua carteira."},
    )

    assert response.status_code == 200
    assert response.json()["data"]["name"] == "Analise de carteira"
