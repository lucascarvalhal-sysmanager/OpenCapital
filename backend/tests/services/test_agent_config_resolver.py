from __future__ import annotations

import pytest

from app.core.exceptions import AppException
from app.services.agent_config_resolver import AgentConfigResolver


class _FakeSnapshot:
    def __init__(self, payload: dict | None, doc_id: str) -> None:
        self._payload = payload
        self.id = doc_id
        self.exists = payload is not None

    def to_dict(self) -> dict:
        return dict(self._payload or {})


class _FakeCollection:
    def __init__(self, docs: dict[str, dict] | None = None) -> None:
        self._docs = docs or {}

    def stream(self):
        return [_FakeSnapshot(payload, doc_id) for doc_id, payload in self._docs.items()]


class _FakeDB:
    def __init__(self, docs: dict[str, dict] | None = None) -> None:
        self._collection = _FakeCollection(docs)

    def collection(self, name: str) -> _FakeCollection:
        return self._collection


_ACTIVE_AGENT = {
    "name": "News IA",
    "slug": "news",
    "status": "active",
    "runtime_endpoint": "https://news.run.app",
}

_INACTIVE_AGENT = {
    "name": "Portfolio IA",
    "slug": "portfolio",
    "status": "inactive",
    "runtime_endpoint": "https://portfolio.run.app",
}

_NO_ENDPOINT_AGENT = {
    "name": "Image IA",
    "slug": "image-analysis",
    "status": "active",
    "runtime_endpoint": "",
}


def test_resolve_active_agent() -> None:
    resolver = AgentConfigResolver(db_client=_FakeDB({"agent-1": _ACTIVE_AGENT}))
    result = resolver.resolve_by_slug("news")

    assert result["id"] == "agent-1"
    assert result["slug"] == "news"
    assert result["name"] == "News IA"
    assert result["runtime_endpoint"] == "https://news.run.app"
    assert result["status"] == "active"


def test_resolve_unknown_slug_raises_404() -> None:
    resolver = AgentConfigResolver(db_client=_FakeDB({"agent-1": _ACTIVE_AGENT}))

    with pytest.raises(AppException) as exc:
        resolver.resolve_by_slug("unknown")

    assert exc.value.status_code == 404


def test_resolve_empty_slug_raises_404() -> None:
    resolver = AgentConfigResolver(db_client=_FakeDB())

    with pytest.raises(AppException) as exc:
        resolver.resolve_by_slug("")

    assert exc.value.status_code == 404


def test_resolve_inactive_agent_raises_503() -> None:
    resolver = AgentConfigResolver(db_client=_FakeDB({"agent-2": _INACTIVE_AGENT}))

    with pytest.raises(AppException) as exc:
        resolver.resolve_by_slug("portfolio")

    assert exc.value.status_code == 503
    assert "inativo" in exc.value.detail


def test_resolve_no_endpoint_raises_503() -> None:
    resolver = AgentConfigResolver(db_client=_FakeDB({"agent-3": _NO_ENDPOINT_AGENT}))

    with pytest.raises(AppException) as exc:
        resolver.resolve_by_slug("image-analysis")

    assert exc.value.status_code == 503
    assert "endpoint" in exc.value.detail
