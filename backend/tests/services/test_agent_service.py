from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from app.core.exceptions import AppException
from app.services.agent_provider import NonTransientProviderError, TransientProviderError
from app.services.agent_service import AgentService, _CircuitBreakerState


class _FakeSnapshot:
    def __init__(self, payload: dict, doc_id: str, exists: bool = True) -> None:
        self._payload = payload
        self.id = doc_id
        self.exists = exists

    def to_dict(self) -> dict:
        return dict(self._payload)


class _FakeDocRef:
    def __init__(self, snapshot: _FakeSnapshot | None) -> None:
        self._snapshot = snapshot
        self._store: dict[str, dict] | None = None
        self._doc_id: str | None = None

    def bind_store(self, store: dict[str, dict], doc_id: str) -> _FakeDocRef:
        self._store = store
        self._doc_id = doc_id
        return self

    def get(self) -> _FakeSnapshot:
        if self._store is not None and self._doc_id is not None:
            payload = self._store.get(self._doc_id)
            return _FakeSnapshot(payload or {}, doc_id=self._doc_id, exists=payload is not None)
        if self._snapshot is None:
            return _FakeSnapshot({}, doc_id="", exists=False)
        return self._snapshot

    def set(self, data: dict) -> None:
        if self._store is None or self._doc_id is None:
            return
        self._store[self._doc_id] = dict(data)


class _FakeCollection:
    def __init__(self, docs: list[dict] | None = None, mapping: dict[str, dict] | None = None) -> None:
        self._docs = docs or []
        self._mapping = mapping

    def document(self, doc_id: str) -> _FakeDocRef:
        if self._mapping is not None:
            if doc_id in self._mapping:
                return _FakeDocRef(_FakeSnapshot(payload=self._mapping[doc_id], doc_id=doc_id)).bind_store(
                    self._mapping, doc_id
                )
            return _FakeDocRef(None).bind_store(self._mapping, doc_id)
        for item in self._docs:
            if item.get("id") == doc_id:
                return _FakeDocRef(_FakeSnapshot(payload=item, doc_id=doc_id))
        return _FakeDocRef(None)


class _FakeDB:
    def __init__(self, docs: list[dict], users: dict[str, dict] | None = None) -> None:
        self._docs = docs
        self._users = users or {}

    def collection(self, name: str):
        if name == "agent_configs":
            return _FakeCollection(self._docs)
        if name == "users":
            return _FakeCollection(mapping=self._users)
        if name == "agent_sessions":
            return _FakeCollection(mapping={})
        if name in ("recommendations", "audit_logs"):
            return _FakeCollection(mapping={})
        if name == "agent_registry":
            return _FakeCollection([])
        raise AssertionError(f"unexpected collection {name}")


class _FakeProvider:
    def __init__(
        self,
        invoke_result: Any = None,
        invoke_exc: Exception | None = None,
        session_result: dict[str, Any] | None = None,
        list_result: list[dict[str, Any]] | None = None,
        get_result: dict[str, Any] | None = None,
    ) -> None:
        self._invoke_result = invoke_result or {"result": {"kind": "markdown", "data": "pong"}}
        self._invoke_exc = invoke_exc
        self._session_result = session_result or {"session_id": "sess-1", "name": "Nova conversa"}
        self._list_result = list_result or []
        self._get_result = get_result or {"session_id": "s1", "events": []}
        self.invoke_called = False

    async def invoke(self, **_kwargs) -> Any:
        self.invoke_called = True
        if self._invoke_exc:
            raise self._invoke_exc
        return self._invoke_result

    async def create_session(self, **_kwargs) -> dict[str, Any]:
        return self._session_result

    async def list_sessions(self, **_kwargs) -> list[dict[str, Any]]:
        return self._list_result

    async def get_session(self, **_kwargs) -> dict[str, Any]:
        return self._get_result

    async def delete_session(self, **_kwargs) -> None:
        pass


def _build_service(
    status: str = "active",
    endpoint: str = "https://agent.run.app",
    provider: _FakeProvider | None = None,
) -> AgentService:
    db = _FakeDB(
        [
            {
                "id": "agent-1",
                "name": "Agent",
                "status": status,
                "runtime_endpoint": endpoint,
                "interaction_mode": "conversation",
                "transport_mode": "request_response",
                "result_mode": "markdown",
                "config": {"timeout_seconds": 1.0},
            }
        ],
        users={
            "user-1": {
                "traderLevel": "intermediario",
                "assessmentCompleted": True,
                "termsAccepted": True,
            }
        },
    )
    service = AgentService(db_client=db, provider=provider or _FakeProvider())
    service.settings.agent_runtime_retry_attempts = 2
    service.settings.agent_runtime_circuit_breaker_failure_threshold = 1
    service.settings.agent_runtime_circuit_breaker_cooldown_seconds = 5
    return service


@pytest.mark.asyncio
async def test_invoke_agent_success() -> None:
    provider = _FakeProvider()
    service = _build_service(provider=provider)

    payload = await service.invoke_agent(agent_id="agent-1", user_input="ping", request_id="req-1", caller_uid="u1")

    assert payload["agent_id"] == "agent-1"
    assert payload["status"] == "success"
    assert payload["result"]["kind"] == "markdown"
    assert payload["result"]["data"] == "pong"
    assert service._breaker_by_agent["agent-1"].failure_count == 0
    assert provider.invoke_called is True


@pytest.mark.asyncio
async def test_invoke_agent_inactive_returns_400() -> None:
    service = _build_service(status="inactive")

    with pytest.raises(AppException) as exc:
        await service.invoke_agent(agent_id="agent-1", user_input="ping")

    assert exc.value.code == "AGENT_INACTIVE"
    assert exc.value.status_code == 400


@pytest.mark.asyncio
async def test_invoke_agent_missing_endpoint_returns_422() -> None:
    service = _build_service(endpoint="")

    with pytest.raises(AppException) as exc:
        await service.invoke_agent(agent_id="agent-1", user_input="ping")

    assert exc.value.code == "AGENT_RUNTIME_ENDPOINT_MISSING"
    assert exc.value.status_code == 422


@pytest.mark.asyncio
async def test_invoke_agent_not_found_returns_404() -> None:
    service = _build_service()

    with pytest.raises(AppException) as exc:
        await service.invoke_agent(agent_id="nonexistent", user_input="ping")

    assert exc.value.code == "AGENT_NOT_FOUND"
    assert exc.value.status_code == 404


@pytest.mark.asyncio
async def test_invoke_agent_transient_error_opens_breaker() -> None:
    provider = _FakeProvider(invoke_exc=TransientProviderError("upstream timeout"))
    service = _build_service(provider=provider)

    with pytest.raises(AppException) as exc:
        await service.invoke_agent(agent_id="agent-1", user_input="ping")

    assert exc.value.code == "AGENT_RUNTIME_UNAVAILABLE"
    assert exc.value.status_code == 503
    assert service._breaker_by_agent["agent-1"].open_until is not None


@pytest.mark.asyncio
async def test_invoke_agent_fast_fails_when_breaker_open() -> None:
    provider = _FakeProvider()
    service = _build_service(provider=provider)
    service._breaker_by_agent["agent-1"] = _CircuitBreakerState(
        failure_count=3,
        open_until=datetime.now(UTC) + timedelta(seconds=30),
    )

    with pytest.raises(AppException) as exc:
        await service.invoke_agent(agent_id="agent-1", user_input="ping")

    assert exc.value.code == "AGENT_RUNTIME_UNAVAILABLE"
    assert exc.value.status_code == 503
    assert provider.invoke_called is False


@pytest.mark.asyncio
async def test_invoke_non_transient_does_not_retry() -> None:
    provider = _FakeProvider(invoke_exc=NonTransientProviderError("bad input", status_code=422))
    service = _build_service(provider=provider)

    with pytest.raises(AppException) as exc:
        await service.invoke_agent(agent_id="agent-1", user_input="ping")

    assert exc.value.code == "AGENT_RUNTIME_ERROR"
    assert exc.value.status_code == 422
    # Non-transient should NOT affect circuit breaker
    assert service._breaker_by_agent.get("agent-1") is None or service._breaker_by_agent["agent-1"].failure_count == 0


@pytest.mark.asyncio
async def test_create_session_success() -> None:
    provider = _FakeProvider(session_result={"session_id": "sess-new", "name": "Nova conversa"})
    service = _build_service(provider=provider)

    result = await service.create_session(
        agent_id="agent-1",
        caller_uid="user-1",
        user_role="trader",
        subscription="active",
    )

    assert result["session_id"] == "sess-new"
    assert result["created"] is True


@pytest.mark.asyncio
async def test_list_sessions_success() -> None:
    sessions = [{"session_id": "s1", "name": "conversa", "user_id": "user-1", "last_update_time": 100}]
    provider = _FakeProvider(list_result=sessions)
    service = _build_service(provider=provider)

    result = await service.list_sessions(agent_id="agent-1", caller_uid="user-1")

    assert len(result["sessions"]) == 1
    assert result["sessions"][0]["session_id"] == "s1"


@pytest.mark.asyncio
async def test_delete_session_success() -> None:
    provider = _FakeProvider()
    service = _build_service(provider=provider)

    result = await service.delete_session(agent_id="agent-1", session_id="s1", caller_uid="user-1")

    assert result["deleted"] is True


def test_submit_feedback_requires_authenticated_user() -> None:
    service = _build_service()

    with pytest.raises(AppException) as exc:
        service.submit_feedback(
            agent_id="agent-1",
            recommendation_id="rec-1",
            rating=5,
            comment="otimo",
            caller_uid=None,
        )

    assert exc.value.code == "UNAUTHORIZED"
    assert exc.value.status_code == 401


def test_submit_feedback_delegates_to_audit_service(monkeypatch: pytest.MonkeyPatch) -> None:
    service = _build_service()

    monkeypatch.setattr(
        service.audit_service,
        "submit_feedback",
        lambda **kwargs: {
            "status": "saved",
            "recommendation_id": kwargs["recommendation_id"],
            "agent_id": kwargs["agent_id"],
            "feedback": {"rating": kwargs["rating"], "comment": kwargs["comment"]},
        },
    )

    result = service.submit_feedback(
        agent_id="agent-1",
        recommendation_id="rec-1",
        rating=4,
        comment="bom",
        caller_uid="user-1",
    )

    assert result["status"] == "saved"
    assert result["recommendation_id"] == "rec-1"


def test_compose_input_with_session_context() -> None:
    service = _build_service()
    composed = service._compose_input_with_state(
        user_input="comprar PETR4",
        session_state={"user": {"uid": "user-1"}, "market": "B3"},
    )

    assert "[SESSION_STATE]" in composed
    assert "comprar PETR4" in composed


def test_ensure_required_session_state_populates_user_name() -> None:
    service = _build_service()
    state = service._ensure_required_session_state(
        session_state={"investmentMode": "curto_prazo"},
        fallback_user_id="uid-1",
    )

    assert state["userName"] == "uid-1"
    assert state["investmentMode"] == "curto_prazo"
    assert state["marketKnowledge"] == "basico"


def test_retrocompatibility_engine_endpoint_to_runtime_endpoint() -> None:
    """Legacy docs with engine_endpoint should be read as runtime_endpoint."""
    db = _FakeDB(
        [
            {
                "id": "legacy-agent",
                "name": "Legacy",
                "status": "active",
                "engine_endpoint": "https://old-agent.run.app",
                "config": {},
            }
        ]
    )
    service = AgentService(db_client=db, provider=_FakeProvider())
    config = service._get_agent_config("legacy-agent")
    assert config["runtime_endpoint"] == "https://old-agent.run.app"
    assert "engine_endpoint" not in config


def test_build_envelope_conversation_markdown() -> None:
    service = _build_service()
    agent = {
        "id": "agent-1",
        "interaction_mode": "conversation",
        "transport_mode": "request_response",
        "result_mode": "markdown",
        "renderer_key": None,
    }
    raw = {"result": {"kind": "markdown", "data": "Hello world"}}
    envelope = service._build_envelope(agent=agent, raw_result=raw, session_id="s1")

    assert envelope["agent_id"] == "agent-1"
    assert envelope["interaction_mode"] == "conversation"
    assert envelope["result"]["kind"] == "markdown"
    assert envelope["result"]["data"] == "Hello world"
    assert envelope["session_id"] == "s1"


def test_build_envelope_action_structured_json() -> None:
    service = _build_service()
    agent = {
        "id": "agent-2",
        "interaction_mode": "action",
        "transport_mode": "request_response",
        "result_mode": "structured_json",
        "renderer_key": "portfolio_card",
    }
    raw = {"result": {"kind": "structured_json", "data": {"stocks": ["PETR4"]}}}
    envelope = service._build_envelope(agent=agent, raw_result=raw, session_id=None)

    assert envelope["interaction_mode"] == "action"
    assert envelope["result"]["kind"] == "structured_json"
    assert envelope["result"]["renderer_key"] == "portfolio_card"
    assert envelope["result"]["data"] == {"stocks": ["PETR4"]}
    assert envelope["session_id"] is None


def test_normalize_adk_events_extracts_final_model_text() -> None:
    service = _build_service()
    adk_events = [
        {
            "content": {
                "parts": [{"text": "thinking about it...", "thought": True}],
                "role": "model",
            },
            "author": "agent",
        },
        {
            "content": {
                "parts": [{"functionCall": {"name": "get_data", "args": {}}}],
                "role": "model",
            },
        },
        {
            "content": {
                "parts": [{"functionResponse": {"name": "get_data", "response": {"result": "ok"}}}],
                "role": "user",
            },
        },
        {
            "content": {
                "parts": [{"text": '{"decision": "compra", "probability": 68}'}],
                "role": "model",
            },
            "invocationId": "inv-123",
            "actions": {"stateDelta": {"trade_response": {"decision": "compra"}}},
        },
    ]

    result = service._normalize_runtime_response(adk_events, result_mode="structured_json")

    assert result["result"]["kind"] == "structured_json"
    assert result["result"]["data"]["decision"] == "compra"
    assert result["result"]["data"]["probability"] == 68
    assert result["session_id"] == "inv-123"


def test_normalize_adk_events_markdown_fallback() -> None:
    service = _build_service()
    adk_events = [
        {
            "content": {
                "parts": [{"text": "Resposta em texto livre"}],
                "role": "model",
            },
        },
    ]

    result = service._normalize_runtime_response(adk_events, result_mode="markdown")

    assert result["result"]["kind"] == "markdown"
    assert result["result"]["data"] == "Resposta em texto livre"


def test_normalize_adk_events_skips_thought_parts() -> None:
    service = _build_service()
    adk_events = [
        {
            "content": {
                "parts": [
                    {"text": "internal reasoning", "thought": True},
                    {"text": "visible answer"},
                ],
                "role": "model",
            },
        },
    ]

    result = service._normalize_runtime_response(adk_events, result_mode="markdown")
    assert result["result"]["data"] == "visible answer"


def test_normalize_canonical_dict_passthrough() -> None:
    service = _build_service()
    canonical = {"result": {"kind": "markdown", "data": "hello"}}

    result = service._normalize_runtime_response(canonical, result_mode="markdown")

    assert result is canonical


@pytest.mark.asyncio
async def test_invoke_agent_normalizes_adk_response() -> None:
    """Integration: invoke with ADK array response produces valid envelope."""
    adk_response = [
        {
            "content": {
                "parts": [{"text": '{"decision": "venda", "probability": 72}'}],
                "role": "model",
            },
            "invocationId": "inv-456",
            "actions": {"stateDelta": {"trade_response": {}}},
        },
    ]
    provider = _FakeProvider(invoke_result=adk_response)
    db = _FakeDB(
        [
            {
                "id": "agent-1",
                "name": "Agent",
                "status": "active",
                "runtime_endpoint": "https://agent.run.app",
                "interaction_mode": "conversation",
                "transport_mode": "request_response",
                "result_mode": "structured_json",
                "config": {"timeout_seconds": 1.0},
            }
        ],
        users={"u1": {"traderLevel": "intermediario", "assessmentCompleted": True, "termsAccepted": True}},
    )
    from app.services.agent_service import AgentService

    service = AgentService(db_client=db, provider=provider)
    service.settings.agent_runtime_retry_attempts = 1

    payload = await service.invoke_agent(agent_id="agent-1", user_input="ping", request_id="req-1", caller_uid="u1")

    assert payload["status"] == "success"
    assert payload["result"]["kind"] == "structured_json"
    assert payload["result"]["data"]["decision"] == "venda"
    assert payload["result"]["data"]["probability"] == 72
