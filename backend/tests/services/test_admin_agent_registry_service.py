from __future__ import annotations

import uuid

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

    def stream(self):
        return [_FakeSnapshot(payload, doc_id) for doc_id, payload in self._docs.items()]

    def document(self, doc_id: str | None = None) -> _FakeDocRef:
        if doc_id is None:
            doc_id = str(uuid.uuid4())[:8]
        return _FakeDocRef(self, doc_id)


class _FakeDB:
    def __init__(self) -> None:
        self._collections: dict[str, _FakeCollection] = {}

    def collection(self, name: str) -> _FakeCollection:
        if name not in self._collections:
            self._collections[name] = _FakeCollection()
        return self._collections[name]


def _valid_payload(**overrides) -> dict:
    base = {
        "name": "News IA",
        "slug": "news-ia",
        "tagline": "Analise de noticias",
        "description": "Agente para analise automatica de noticias financeiras",
        "features": ["Analise de sentimento", "Resumo automatico"],
        "cta_text": "Iniciar conversa",
        "status": "active",
        "runtime_endpoint": "https://news.run.app",
    }
    base.update(overrides)
    return base


def test_create_agent() -> None:
    service = AdminAgentRegistryService(db_client=_FakeDB())
    result = service.create_agent(payload=_valid_payload(), user_uid="admin-1")

    assert result["name"] == "News IA"
    assert result["slug"] == "news-ia"
    assert result["tagline"] == "Analise de noticias"
    assert result["runtimeEndpoint"] == "https://news.run.app"
    assert result["available"] is True
    assert result["createdBy"] == "admin-1"
    assert result["updatedBy"] == "admin-1"
    assert result["id"]


def test_create_agent_without_endpoint_is_unavailable() -> None:
    service = AdminAgentRegistryService(db_client=_FakeDB())
    result = service.create_agent(payload=_valid_payload(runtime_endpoint=""), user_uid="admin-1")

    assert result["available"] is False
    assert result["runtimeEndpoint"] == ""


def test_create_agent_missing_name_raises_422() -> None:
    service = AdminAgentRegistryService(db_client=_FakeDB())

    with pytest.raises(AppException) as exc:
        service.create_agent(payload=_valid_payload(name=""), user_uid="admin-1")

    assert exc.value.status_code == 422
    assert exc.value.field == "name"


def test_create_agent_missing_slug_raises_422() -> None:
    service = AdminAgentRegistryService(db_client=_FakeDB())

    with pytest.raises(AppException) as exc:
        service.create_agent(payload=_valid_payload(slug=""), user_uid="admin-1")

    assert exc.value.status_code == 422
    assert exc.value.field == "slug"


def test_create_agent_invalid_slug_raises_422() -> None:
    service = AdminAgentRegistryService(db_client=_FakeDB())

    with pytest.raises(AppException) as exc:
        service.create_agent(payload=_valid_payload(slug="INVALID SLUG"), user_uid="admin-1")

    assert exc.value.status_code == 422
    assert exc.value.field == "slug"


def test_create_agent_duplicate_slug_raises_409() -> None:
    service = AdminAgentRegistryService(db_client=_FakeDB())
    service.create_agent(payload=_valid_payload(), user_uid="admin-1")

    with pytest.raises(AppException) as exc:
        service.create_agent(payload=_valid_payload(name="Outro Agente"), user_uid="admin-1")

    assert exc.value.status_code == 409
    assert exc.value.field == "slug"


def test_create_agent_missing_tagline_raises_422() -> None:
    service = AdminAgentRegistryService(db_client=_FakeDB())

    with pytest.raises(AppException) as exc:
        service.create_agent(payload=_valid_payload(tagline=""), user_uid="admin-1")

    assert exc.value.status_code == 422
    assert exc.value.field == "tagline"


def test_create_agent_missing_description_raises_422() -> None:
    service = AdminAgentRegistryService(db_client=_FakeDB())

    with pytest.raises(AppException) as exc:
        service.create_agent(payload=_valid_payload(description=""), user_uid="admin-1")

    assert exc.value.status_code == 422
    assert exc.value.field == "description"


def test_create_agent_invalid_url_raises_422() -> None:
    service = AdminAgentRegistryService(db_client=_FakeDB())

    with pytest.raises(AppException) as exc:
        service.create_agent(
            payload=_valid_payload(runtime_endpoint="ftp://not-valid.com"),
            user_uid="admin-1",
        )

    assert exc.value.status_code == 422
    assert exc.value.field == "runtime_endpoint"


def test_create_agent_http_localhost_accepted() -> None:
    service = AdminAgentRegistryService(db_client=_FakeDB())
    result = service.create_agent(
        payload=_valid_payload(runtime_endpoint="http://localhost:8080/agent"),
        user_uid="admin-1",
    )

    assert result["runtimeEndpoint"] == "http://localhost:8080/agent"
    assert result["available"] is True


def test_list_agents() -> None:
    service = AdminAgentRegistryService(db_client=_FakeDB())
    service.create_agent(payload=_valid_payload(name="Zebra", slug="zebra"), user_uid="admin-1")
    service.create_agent(payload=_valid_payload(name="Alpha", slug="alpha"), user_uid="admin-1")

    result = service.list_agents()
    agents = result["agents"]

    assert len(agents) == 2
    assert agents[0]["name"] == "Alpha"
    assert agents[1]["name"] == "Zebra"


def test_get_agent() -> None:
    service = AdminAgentRegistryService(db_client=_FakeDB())
    created = service.create_agent(payload=_valid_payload(), user_uid="admin-1")

    result = service.get_agent(agent_id=created["id"])
    assert result["agent"]["name"] == "News IA"
    assert result["agent"]["slug"] == "news-ia"


def test_get_nonexistent_agent_raises_404() -> None:
    service = AdminAgentRegistryService(db_client=_FakeDB())

    with pytest.raises(AppException) as exc:
        service.get_agent(agent_id="nonexistent")

    assert exc.value.status_code == 404


def test_update_agent() -> None:
    service = AdminAgentRegistryService(db_client=_FakeDB())
    created = service.create_agent(payload=_valid_payload(), user_uid="admin-1")

    updated = service.update_agent(
        agent_id=created["id"],
        payload=_valid_payload(name="News IA v2", runtime_endpoint="https://v2.run.app"),
        user_uid="admin-2",
    )

    assert updated["name"] == "News IA v2"
    assert updated["runtimeEndpoint"] == "https://v2.run.app"
    assert updated["updatedBy"] == "admin-2"


def test_update_agent_slug_uniqueness() -> None:
    service = AdminAgentRegistryService(db_client=_FakeDB())
    service.create_agent(payload=_valid_payload(name="Agent A", slug="agent-a"), user_uid="admin-1")
    b = service.create_agent(payload=_valid_payload(name="Agent B", slug="agent-b"), user_uid="admin-1")

    with pytest.raises(AppException) as exc:
        service.update_agent(
            agent_id=b["id"],
            payload=_valid_payload(name="Agent B", slug="agent-a"),
            user_uid="admin-1",
        )

    assert exc.value.status_code == 409


def test_update_agent_same_slug_allowed() -> None:
    service = AdminAgentRegistryService(db_client=_FakeDB())
    created = service.create_agent(payload=_valid_payload(), user_uid="admin-1")

    updated = service.update_agent(
        agent_id=created["id"],
        payload=_valid_payload(name="News IA Updated"),
        user_uid="admin-1",
    )

    assert updated["name"] == "News IA Updated"
    assert updated["slug"] == "news-ia"


def test_delete_agent() -> None:
    service = AdminAgentRegistryService(db_client=_FakeDB())
    created = service.create_agent(payload=_valid_payload(), user_uid="admin-1")

    service.delete_agent(agent_id=created["id"])

    with pytest.raises(AppException) as exc:
        service.get_agent(agent_id=created["id"])

    assert exc.value.status_code == 404


def test_delete_nonexistent_raises_404() -> None:
    service = AdminAgentRegistryService(db_client=_FakeDB())

    with pytest.raises(AppException) as exc:
        service.delete_agent(agent_id="nonexistent")

    assert exc.value.status_code == 404


def test_features_defaults_to_empty_list() -> None:
    service = AdminAgentRegistryService(db_client=_FakeDB())
    result = service.create_agent(
        payload=_valid_payload(features="not-a-list"),
        user_uid="admin-1",
    )

    assert result["features"] == []


def test_status_defaults_to_active() -> None:
    service = AdminAgentRegistryService(db_client=_FakeDB())
    result = service.create_agent(
        payload=_valid_payload(status="invalid"),
        user_uid="admin-1",
    )

    assert result["status"] == "active"


def test_cta_text_defaults() -> None:
    service = AdminAgentRegistryService(db_client=_FakeDB())
    result = service.create_agent(
        payload=_valid_payload(cta_text=""),
        user_uid="admin-1",
    )

    assert result["ctaText"] == "Iniciar conversa"
