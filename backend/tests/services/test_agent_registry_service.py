from __future__ import annotations

import pytest

from app.core.exceptions import AppException
from app.services.agent_registry_service import AgentRegistryService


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

    def stream(self):
        return [_FakeSnapshot(payload=item, doc_id=item["id"]) for item in self._docs]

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


def test_list_agents_filters_market_and_type() -> None:
    db = _FakeDB(
        [
            {
                "id": "agent-1",
                "name": "News IA",
                "description": "Noticias",
                "type": "news",
                "markets": ["B3", "cripto"],
                "status": "active",
            },
            {
                "id": "agent-2",
                "name": "Chart IA",
                "description": "Grafico",
                "type": "chart",
                "markets": ["indice"],
                "status": "inactive",
            },
        ]
    )
    service = AgentRegistryService(db_client=db)

    data = service.list_agents(market="B3", agent_type="news")

    assert len(data["agents"]) == 1
    assert data["agents"][0]["id"] == "agent-1"


def test_get_agent_details_masks_sensitive_keys() -> None:
    db = _FakeDB(
        [
            {
                "id": "agent-1",
                "name": "News IA",
                "description": "Noticias",
                "type": "news",
                "markets": ["B3"],
                "status": "active",
                "config": {
                    "model": "x",
                    "api_key": "secret-key",
                    "nested": {"token": "secret-token", "safe": "ok"},
                },
            }
        ]
    )
    service = AgentRegistryService(db_client=db)

    data = service.get_agent(agent_id="agent-1")

    assert data["agent"]["config"]["model"] == "x"
    assert "api_key" not in data["agent"]["config"]
    assert "token" not in data["agent"]["config"]["nested"]
    assert data["agent"]["config"]["nested"]["safe"] == "ok"


def test_list_agents_rejects_invalid_market() -> None:
    service = AgentRegistryService(db_client=_FakeDB([]))

    with pytest.raises(AppException) as exc:
        service.list_agents(market="forex", agent_type=None)

    assert exc.value.code == "VALIDATION_ERROR"
    assert exc.value.status_code == 400


def test_get_agent_not_found_raises_404() -> None:
    service = AgentRegistryService(db_client=_FakeDB([]))

    with pytest.raises(AppException) as exc:
        service.get_agent(agent_id="missing")

    assert exc.value.code == "AGENT_NOT_FOUND"
    assert exc.value.status_code == 404
