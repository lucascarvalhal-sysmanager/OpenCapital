from __future__ import annotations

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.main import app


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client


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
        image_base64: str | None = None,
    ) -> dict:
        return {
            "agent_id": agent_id,
            "status": "success",
            "duration_ms": 10,
            "result": {"output": f"ok:{user_input}:{caller_uid}:{request_id}"},
            "recommendation_id": "rec-ws-1",
            "session_id": session_id,
        }


def test_ws_rejects_missing_token(client: TestClient) -> None:
    with pytest.raises(WebSocketDisconnect) as exc:
        with client.websocket_connect("/api/v1/agents/agent-1/stream"):
            pass

    assert exc.value.code == 1008


def test_ws_rejects_non_trader(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_auth(monkeypatch, role="admin")

    with pytest.raises(WebSocketDisconnect) as exc:
        with client.websocket_connect("/api/v1/agents/agent-1/stream?token=fake"):
            pass

    assert exc.value.code == 1008


def test_ws_streams_thinking_and_response(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.api.v1 import agents_ws_router as module

    _patch_auth(monkeypatch, role="trader")
    monkeypatch.setattr(module, "get_agent_service", lambda: _DummyAgentService())

    with client.websocket_connect("/api/v1/agents/agent-1/stream?token=fake") as ws:
        ws.send_json({"type": "agent_request", "payload": {"input": "ping", "session_id": "sess-1"}})

        first = ws.receive_json()
        second = ws.receive_json()

        assert first["type"] == "agent_thinking"
        assert first["payload"]["agent_id"] == "agent-1"
        assert second["type"] == "agent_response"
        assert second["payload"]["session_id"] == "sess-1"
        assert second["payload"]["recommendation_id"] == "rec-ws-1"


def test_ws_streams_canonical_envelope(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.api.v1 import agents_ws_router as module

    class _CanonicalAgentService:
        async def invoke_agent(self, **_kwargs) -> dict:
            return {
                "agent_id": "agent-1",
                "status": "success",
                "duration_ms": 50,
                "result": {"kind": "structured_json", "renderer_key": "trade_card", "data": {"decision": "compra"}},
                "session_id": "s1",
            }

    _patch_auth(monkeypatch, role="trader")
    monkeypatch.setattr(module, "get_agent_service", lambda: _CanonicalAgentService())

    with client.websocket_connect("/api/v1/agents/agent-1/stream?token=fake") as ws:
        ws.send_json({"type": "agent_request", "payload": {"input": "test"}})
        ws.receive_json()  # thinking
        response = ws.receive_json()

        assert response["type"] == "agent_response"
        result = response["payload"]["result"]
        assert result["kind"] == "structured_json"
        assert result["renderer_key"] == "trade_card"
        assert result["data"]["decision"] == "compra"


def test_ws_rejects_invalid_message_type(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_auth(monkeypatch, role="trader")

    with client.websocket_connect("/api/v1/agents/agent-1/stream?token=fake") as ws:
        ws.send_json({"type": "unknown_event"})
        response = ws.receive_json()

        assert response["type"] == "agent_error"
        assert response["payload"]["code"] == "UNSUPPORTED_MESSAGE_TYPE"
