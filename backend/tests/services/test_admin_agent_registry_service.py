from __future__ import annotations

import pytest

from app.core.exceptions import AppException
from app.services.admin_agent_registry_service import AdminAgentRegistryService


class _FakeSnapshot:
    def __init__(self, payload: dict | None, doc_id: str) -> None:
        self._payload = payload
        self.id = doc_id
        self.exists = payload is not None

    def to_dict(self) -> dict:
        return dict(self._payload or {})


class _FakeDocRef:
    def __init__(self, collection: _FakeCollection, doc_id: str) -> None:
        self._collection = collection
        self.id = doc_id

    def set(self, data: dict) -> None:
        self._collection._docs[self.id] = dict(data)

    def update(self, data: dict) -> None:
        current = dict(self._collection._docs.get(self.id, {}))
        current.update(data)
        self._collection._docs[self.id] = current

    def delete(self) -> None:
        self._collection._docs.pop(self.id, None)

    def get(self) -> _FakeSnapshot:
        return _FakeSnapshot(self._collection._docs.get(self.id), self.id)


class _FakeCollection:
    def __init__(self, docs: dict[str, dict] | None = None) -> None:
        self._docs = docs or {}
        self._counter = 0

    def stream(self):
        return [_FakeSnapshot(payload, doc_id) for doc_id, payload in self._docs.items()]

    def document(self, doc_id: str | None = None) -> _FakeDocRef:
        if doc_id is None:
            self._counter += 1
            doc_id = f"agent-{self._counter}"
        return _FakeDocRef(self, doc_id)


class _FakeDB:
    def __init__(self) -> None:
        self._collections: dict[str, _FakeCollection] = {}

    def collection(self, name: str) -> _FakeCollection:
        if name not in self._collections:
            self._collections[name] = _FakeCollection()
        return self._collections[name]


def _base_payload() -> dict:
    return {
        "name": "Scalper IA",
        "description": "Opera scalping",
        "type": "scalper",
        "markets": ["B3", "cripto"],
        "status": "active",
        "runtime_endpoint": "https://agent-scalper-xyz.run.app",
        "interaction_mode": "conversation",
        "transport_mode": "request_response",
        "result_mode": "markdown",
        "renderer_key": None,
        "supports_session": True,
        "input_schema": None,
        "config": {"risk": "low"},
    }


def test_create_agent_sets_audit_fields() -> None:
    service = AdminAgentRegistryService(db_client=_FakeDB())

    created = service.create_agent(payload=_base_payload(), user_uid="admin-1")

    assert created["id"] == "agent-1"
    assert created["created_by"] == "admin-1"
    assert created["updated_by"] == "admin-1"
    assert created["status"] == "active"
    assert created["runtime_endpoint"] == "https://agent-scalper-xyz.run.app"
    assert created["interaction_mode"] == "conversation"
    assert created["transport_mode"] == "request_response"
    assert created["result_mode"] == "markdown"
    assert created["supports_session"] is True
    assert created["renderer_key"] is None
    assert created["input_schema"] is None


def test_create_agent_action_mode() -> None:
    service = AdminAgentRegistryService(db_client=_FakeDB())

    payload = {
        **_base_payload(),
        "interaction_mode": "action",
        "transport_mode": "request_response",
        "result_mode": "structured_json",
        "renderer_key": "portfolio-card",
        "supports_session": False,
        "input_schema": {"type": "object", "properties": {"ticker": {"type": "string"}}},
    }

    created = service.create_agent(payload=payload, user_uid="admin-1")

    assert created["interaction_mode"] == "action"
    assert created["result_mode"] == "structured_json"
    assert created["renderer_key"] == "portfolio-card"
    assert created["supports_session"] is False
    assert created["input_schema"]["type"] == "object"


def test_action_with_session_raises_validation_error() -> None:
    service = AdminAgentRegistryService(db_client=_FakeDB())

    with pytest.raises(AppException) as exc:
        service.create_agent(
            payload={
                **_base_payload(),
                "interaction_mode": "action",
                "supports_session": True,
            },
            user_uid="admin-1",
        )

    assert exc.value.code == "VALIDATION_ERROR"
    assert exc.value.status_code == 422
    assert "sessao" in exc.value.detail.lower()


def test_action_with_stream_raises_validation_error() -> None:
    service = AdminAgentRegistryService(db_client=_FakeDB())

    with pytest.raises(AppException) as exc:
        service.create_agent(
            payload={
                **_base_payload(),
                "interaction_mode": "action",
                "transport_mode": "stream",
                "supports_session": False,
            },
            user_uid="admin-1",
        )

    assert exc.value.code == "VALIDATION_ERROR"
    assert exc.value.status_code == 422
    assert "request_response" in exc.value.detail.lower()


def test_update_agent_preserves_created_fields() -> None:
    service = AdminAgentRegistryService(db_client=_FakeDB())
    created = service.create_agent(payload=_base_payload(), user_uid="admin-1")

    updated = service.update_agent(
        agent_id=created["id"],
        payload={
            "name": "Scalper IA V2",
            "description": "Atualizado",
            "type": "scalper",
            "markets": ["indice"],
            "status": "inactive",
            "runtime_endpoint": "https://agent-scalper-v2.run.app",
            "interaction_mode": "action",
            "transport_mode": "request_response",
            "result_mode": "structured_json",
            "renderer_key": "scalper-card",
            "supports_session": False,
            "config": {"risk": "medium"},
        },
        user_uid="admin-2",
    )

    assert updated["created_by"] == "admin-1"
    assert updated["updated_by"] == "admin-2"
    assert updated["status"] == "inactive"
    assert updated["markets"] == ["indice"]
    assert updated["runtime_endpoint"] == "https://agent-scalper-v2.run.app"
    assert updated["interaction_mode"] == "action"
    assert updated["result_mode"] == "structured_json"
    assert updated["renderer_key"] == "scalper-card"


def test_invalid_market_raises_validation_error() -> None:
    service = AdminAgentRegistryService(db_client=_FakeDB())

    with pytest.raises(AppException) as exc:
        service.create_agent(
            payload={
                **_base_payload(),
                "markets": ["forex"],
            },
            user_uid="admin-1",
        )

    assert exc.value.code == "VALIDATION_ERROR"
    assert exc.value.status_code == 422


def test_delete_agent_and_not_found() -> None:
    service = AdminAgentRegistryService(db_client=_FakeDB())
    created = service.create_agent(payload=_base_payload(), user_uid="admin-1")

    service.delete_agent(agent_id=created["id"])

    with pytest.raises(AppException) as exc:
        service.get_agent(agent_id=created["id"])

    assert exc.value.code == "AGENT_NOT_FOUND"
    assert exc.value.status_code == 404


def test_retrocompatibility_engine_endpoint_read() -> None:
    """Docs legados com engine_endpoint devem ser lidos como runtime_endpoint."""
    db = _FakeDB()
    col = db.collection("agent_configs")
    col._docs["legacy-1"] = {
        "id": "legacy-1",
        "name": "Legacy Agent",
        "description": "desc",
        "type": "legacy",
        "markets": ["B3"],
        "status": "active",
        "engine_endpoint": "projects/a/locations/us/reasoningEngines/1",
        "config": {},
    }

    service = AdminAgentRegistryService(db_client=db)
    result = service.get_agent(agent_id="legacy-1")
    agent = result["agent"]

    assert agent["runtime_endpoint"] == "projects/a/locations/us/reasoningEngines/1"
    assert "engine_endpoint" not in agent
    assert agent["interaction_mode"] == "conversation"
    assert agent["transport_mode"] == "request_response"
    assert agent["result_mode"] == "markdown"
    assert agent["supports_session"] is True


def test_invalid_interaction_mode_raises_error() -> None:
    service = AdminAgentRegistryService(db_client=_FakeDB())

    with pytest.raises(AppException) as exc:
        service.create_agent(
            payload={**_base_payload(), "interaction_mode": "invalid"},
            user_uid="admin-1",
        )

    assert exc.value.code == "VALIDATION_ERROR"


def test_invalid_input_schema_raises_error() -> None:
    service = AdminAgentRegistryService(db_client=_FakeDB())

    with pytest.raises(AppException) as exc:
        service.create_agent(
            payload={**_base_payload(), "input_schema": "not-a-dict"},
            user_uid="admin-1",
        )

    assert exc.value.code == "VALIDATION_ERROR"
