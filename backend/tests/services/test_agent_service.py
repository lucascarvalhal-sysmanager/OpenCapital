from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from app.core.exceptions import AppException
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
        self._sessions: dict[str, dict] = {}

    def collection(self, name: str):
        if name == "agent_configs":
            return _FakeCollection(self._docs)
        if name == "users":
            return _FakeCollection(mapping=self._users)
        if name == "agent_sessions":
            return _FakeCollection(mapping=self._sessions)
        raise AssertionError(f"unexpected collection {name}")


def _build_service(
    status: str = "active",
    endpoint: str = "projects/p/locations/us/reasoningEngines/1",
) -> AgentService:
    db = _FakeDB(
        [
            {
                "id": "agent-1",
                "name": "Agent",
                "status": status,
                "engine_endpoint": endpoint,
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
    service = AgentService(db_client=db)
    service.settings.agent_engine_retry_attempts = 2
    service.settings.agent_engine_circuit_breaker_failure_threshold = 1
    service.settings.agent_engine_circuit_breaker_cooldown_seconds = 5
    return service


@pytest.mark.asyncio
async def test_invoke_agent_success(monkeypatch: pytest.MonkeyPatch) -> None:
    service = _build_service()

    async def _fake_engine(**_):
        return {"output": "pong"}

    monkeypatch.setattr(service, "_call_agent_engine", _fake_engine)

    payload = await service.invoke_agent(agent_id="agent-1", user_input="ping", request_id="req-1", caller_uid="u1")

    assert payload["agent_id"] == "agent-1"
    assert payload["status"] == "success"
    assert payload["result"]["output"] == "pong"
    assert service._breaker_by_agent["agent-1"].failure_count == 0


@pytest.mark.asyncio
async def test_invoke_agent_inactive_returns_409() -> None:
    service = _build_service(status="inactive")

    with pytest.raises(AppException) as exc:
        await service.invoke_agent(agent_id="agent-1", user_input="ping")

    assert exc.value.code == "AGENT_INACTIVE"
    assert exc.value.status_code == 409


@pytest.mark.asyncio
async def test_invoke_agent_missing_endpoint_returns_422() -> None:
    service = _build_service(endpoint="")

    with pytest.raises(AppException) as exc:
        await service.invoke_agent(agent_id="agent-1", user_input="ping")

    assert exc.value.code == "AGENT_ENGINE_ENDPOINT_MISSING"
    assert exc.value.status_code == 422


@pytest.mark.asyncio
async def test_invoke_agent_transient_error_opens_breaker(monkeypatch: pytest.MonkeyPatch) -> None:
    service = _build_service()

    async def _raise_timeout(**_):
        raise TimeoutError("upstream timeout")

    monkeypatch.setattr(service, "_call_agent_engine", _raise_timeout)

    with pytest.raises(AppException) as exc:
        await service.invoke_agent(agent_id="agent-1", user_input="ping")

    assert exc.value.code == "AGENT_ENGINE_UNAVAILABLE"
    assert exc.value.status_code == 503
    assert service._breaker_by_agent["agent-1"].open_until is not None


@pytest.mark.asyncio
async def test_invoke_agent_fast_fails_when_breaker_open(monkeypatch: pytest.MonkeyPatch) -> None:
    service = _build_service()
    service._breaker_by_agent["agent-1"] = _CircuitBreakerState(
        failure_count=3,
        open_until=datetime.now(UTC) + timedelta(seconds=30),
    )

    async def _unexpected(**_):
        raise AssertionError("should not call engine while breaker is open")

    monkeypatch.setattr(service, "_call_agent_engine", _unexpected)

    with pytest.raises(AppException) as exc:
        await service.invoke_agent(agent_id="agent-1", user_input="ping")

    assert exc.value.code == "AGENT_ENGINE_UNAVAILABLE"
    assert exc.value.status_code == 503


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


def test_remote_session_id_is_deterministic_and_safe() -> None:
    service = _build_service()
    local_session = "bAx4ozlMkmbmsMbcrckDw4TQA7b2__L2Q10dqBJuogP7lWi6jc"

    remote_a = service._remote_session_id(local_session)
    remote_b = service._remote_session_id(local_session)

    assert remote_a == remote_b
    assert remote_a is not None
    assert remote_a.startswith("s-")
    assert len(remote_a) == 42


def test_contains_session_not_found_detection() -> None:
    service = _build_service()
    events = [{"code": 498, "message": "Session not found: s-abc"}]
    assert service._contains_session_not_found(events) is True

    other_events = [{"code": 400, "message": "invalid argument"}]
    assert service._contains_session_not_found(other_events) is False
