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

    def get(self) -> _FakeSnapshot:
        if self._snapshot is None:
            return _FakeSnapshot({}, doc_id="", exists=False)
        return self._snapshot


class _FakeCollection:
    def __init__(self, docs: list[dict]) -> None:
        self._docs = docs

    def document(self, doc_id: str) -> _FakeDocRef:
        for item in self._docs:
            if item["id"] == doc_id:
                return _FakeDocRef(_FakeSnapshot(payload=item, doc_id=doc_id))
        return _FakeDocRef(None)


class _FakeDB:
    def __init__(self, docs: list[dict]) -> None:
        self._docs = docs

    def collection(self, name: str):
        assert name == "agent_configs"
        return _FakeCollection(self._docs)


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
        ]
    )
    service = AgentService(db_client=db)
    service.settings.agent_engine_retry_attempts = 2
    service.settings.agent_engine_circuit_breaker_failure_threshold = 1
    service.settings.agent_engine_circuit_breaker_cooldown_seconds = 5
    return service


def test_invoke_agent_success(monkeypatch: pytest.MonkeyPatch) -> None:
    service = _build_service()

    monkeypatch.setattr(
        service,
        "_call_agent_engine",
        lambda **_: {"output": "pong"},
    )

    payload = service.invoke_agent(agent_id="agent-1", user_input="ping", request_id="req-1", caller_uid="u1")

    assert payload["agent_id"] == "agent-1"
    assert payload["status"] == "success"
    assert payload["result"]["output"] == "pong"
    assert service._breaker_by_agent["agent-1"].failure_count == 0


def test_invoke_agent_inactive_returns_409() -> None:
    service = _build_service(status="inactive")

    with pytest.raises(AppException) as exc:
        service.invoke_agent(agent_id="agent-1", user_input="ping")

    assert exc.value.code == "AGENT_INACTIVE"
    assert exc.value.status_code == 409


def test_invoke_agent_missing_endpoint_returns_422() -> None:
    service = _build_service(endpoint="")

    with pytest.raises(AppException) as exc:
        service.invoke_agent(agent_id="agent-1", user_input="ping")

    assert exc.value.code == "AGENT_ENGINE_ENDPOINT_MISSING"
    assert exc.value.status_code == 422


def test_invoke_agent_transient_error_opens_breaker(monkeypatch: pytest.MonkeyPatch) -> None:
    service = _build_service()

    def _raise_timeout(**_):
        raise TimeoutError("upstream timeout")

    monkeypatch.setattr(service, "_call_agent_engine", _raise_timeout)

    with pytest.raises(AppException) as exc:
        service.invoke_agent(agent_id="agent-1", user_input="ping")

    assert exc.value.code == "AGENT_ENGINE_UNAVAILABLE"
    assert exc.value.status_code == 503
    assert service._breaker_by_agent["agent-1"].open_until is not None


def test_invoke_agent_fast_fails_when_breaker_open(monkeypatch: pytest.MonkeyPatch) -> None:
    service = _build_service()
    service._breaker_by_agent["agent-1"] = _CircuitBreakerState(
        failure_count=3,
        open_until=datetime.now(UTC) + timedelta(seconds=30),
    )

    def _unexpected(**_):
        raise AssertionError("should not call engine while breaker is open")

    monkeypatch.setattr(service, "_call_agent_engine", _unexpected)

    with pytest.raises(AppException) as exc:
        service.invoke_agent(agent_id="agent-1", user_input="ping")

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
