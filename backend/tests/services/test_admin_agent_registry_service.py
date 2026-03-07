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
        "engine_endpoint": "projects/a/locations/us-central1/reasoningEngines/123",
        "config": {"risk": "low"},
    }


def test_create_agent_sets_audit_fields() -> None:
    service = AdminAgentRegistryService(db_client=_FakeDB())

    created = service.create_agent(payload=_base_payload(), user_uid="admin-1")

    assert created["id"] == "agent-1"
    assert created["created_by"] == "admin-1"
    assert created["updated_by"] == "admin-1"
    assert created["status"] == "active"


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
            "engine_endpoint": "projects/a/locations/us-central1/reasoningEngines/999",
            "config": {"risk": "medium"},
        },
        user_uid="admin-2",
    )

    assert updated["created_by"] == "admin-1"
    assert updated["updated_by"] == "admin-2"
    assert updated["status"] == "inactive"
    assert updated["markets"] == ["indice"]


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
