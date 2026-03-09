from __future__ import annotations

import pytest

from app.core.exceptions import AppException
from app.services.agent_registry_service import AgentRegistryService


class _FakeSnapshot:
    def __init__(self, payload: dict, doc_id: str) -> None:
        self._payload = payload
        self.id = doc_id

    def to_dict(self) -> dict:
        return dict(self._payload)


class _FakeCollection:
    def __init__(self, docs: list[dict]) -> None:
        self._docs = docs

    def stream(self):
        return [_FakeSnapshot(payload=item, doc_id=item.get("id", "")) for item in self._docs]


class _FakeDB:
    def __init__(self, docs: list[dict]) -> None:
        self._docs = docs

    def collection(self, name: str):
        assert name == "agent_registry"
        return _FakeCollection(self._docs)


def test_list_agents_returns_only_active() -> None:
    db = _FakeDB(
        [
            {
                "id": "agent-1",
                "name": "News IA",
                "slug": "news",
                "tagline": "Noticias",
                "description": "Resumo diario",
                "features": ["Resumo"],
                "cta_text": "Ver noticias",
                "status": "active",
                "runtime_endpoint": "https://news.run.app",
            },
            {
                "id": "agent-2",
                "name": "Chart IA",
                "slug": "chart",
                "tagline": "Graficos",
                "description": "Analise de graficos",
                "features": [],
                "cta_text": "Analisar",
                "status": "inactive",
                "runtime_endpoint": "",
            },
        ]
    )
    service = AgentRegistryService(db_client=db)

    data = service.list_agents()

    assert len(data["agents"]) == 1
    assert data["agents"][0]["slug"] == "news"
    assert data["agents"][0]["available"] is True


def test_list_agents_does_not_expose_runtime_endpoint() -> None:
    db = _FakeDB(
        [
            {
                "id": "agent-1",
                "name": "News IA",
                "slug": "news",
                "tagline": "Noticias",
                "description": "Resumo",
                "status": "active",
                "runtime_endpoint": "https://secret.run.app",
            },
        ]
    )
    service = AgentRegistryService(db_client=db)

    data = service.list_agents()

    agent = data["agents"][0]
    assert "runtimeEndpoint" not in agent
    assert "runtime_endpoint" not in agent
    assert agent["available"] is True


def test_get_agent_by_slug_returns_agent() -> None:
    db = _FakeDB(
        [
            {
                "id": "agent-1",
                "name": "News IA",
                "slug": "news",
                "tagline": "Noticias",
                "description": "Resumo",
                "status": "active",
                "runtime_endpoint": "https://news.run.app",
            },
        ]
    )
    service = AgentRegistryService(db_client=db)

    data = service.get_agent_by_slug(slug="news")

    assert data["agent"]["slug"] == "news"
    assert data["agent"]["name"] == "News IA"


def test_get_agent_by_slug_not_found_raises_404() -> None:
    service = AgentRegistryService(db_client=_FakeDB([]))

    with pytest.raises(AppException) as exc:
        service.get_agent_by_slug(slug="missing")

    assert exc.value.code == "AGENT_NOT_FOUND"
    assert exc.value.status_code == 404


def test_list_agents_marks_unavailable_when_no_endpoint() -> None:
    db = _FakeDB(
        [
            {
                "id": "agent-1",
                "name": "Draft IA",
                "slug": "draft",
                "tagline": "Em desenvolvimento",
                "description": "Agente sem endpoint",
                "status": "active",
                "runtime_endpoint": "",
            },
        ]
    )
    service = AgentRegistryService(db_client=db)

    data = service.list_agents()

    assert data["agents"][0]["available"] is False
