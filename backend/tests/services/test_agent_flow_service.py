from __future__ import annotations

import asyncio

import pytest

from app.core.exceptions import AppException
from app.services.agent_config_resolver import AgentConfigResolver
from app.services.agent_flow_service import AgentFlowService
from app.services.agent_flows.base import FlowContext, FlowResult


class _FakeSnapshot:
    def __init__(self, payload: dict, doc_id: str) -> None:
        self._payload = payload
        self.id = doc_id

    def to_dict(self) -> dict:
        return dict(self._payload)


class _FakeCollection:
    def __init__(self, docs: dict[str, dict]) -> None:
        self._docs = docs

    def stream(self):
        return [_FakeSnapshot(p, d) for d, p in self._docs.items()]


class _FakeDB:
    def __init__(self, docs: dict[str, dict]) -> None:
        self._collection = _FakeCollection(docs)

    def collection(self, name: str) -> _FakeCollection:
        return self._collection


_NEWS_AGENT = {
    "name": "News IA",
    "slug": "news",
    "status": "active",
    "runtime_endpoint": "https://news.run.app",
}


class _FakeAuditService:
    """Audit service stub that records calls without touching Firebase."""
    def __init__(self) -> None:
        self.calls: list[dict] = []

    def log_flow_execution(self, **kwargs) -> str:
        self.calls.append(kwargs)
        return "audit-fake-id"


class _FakeFlowResultService:
    """FlowResultService stub that avoids Firebase initialization."""
    def save_result(self, **kwargs) -> str:
        return "fake-result-id"

    def submit_feedback(self, **kwargs) -> dict:
        return {"feedback": {"outcome": "hit", "rating": 5}}


def _make_service(docs: dict[str, dict] | None = None) -> AgentFlowService:
    db = _FakeDB({"agent-1": _NEWS_AGENT} if docs is None else docs)
    resolver = AgentConfigResolver(db_client=db)
    return AgentFlowService(
        resolver=resolver,
        audit_service=_FakeAuditService(),
        flow_result_service=_FakeFlowResultService(),
    )


def _run(coro):
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


def test_unsupported_slug_raises_404() -> None:
    service = _make_service()

    with pytest.raises(AppException) as exc:
        _run(service.run_flow(slug="unknown-agent", user_input="test", user_id="user-1"))

    assert exc.value.status_code == 404
    assert "nao e suportado" in exc.value.detail


def test_slug_in_catalog_but_not_in_registry_raises_404() -> None:
    # "news" is a supported slug but not in the (empty) registry
    service = _make_service(docs={})

    with pytest.raises(AppException) as exc:
        _run(service.run_flow(slug="news", user_input="test", user_id="user-1"))

    assert exc.value.status_code == 404


def test_inactive_agent_raises_503() -> None:
    inactive = dict(_NEWS_AGENT, status="inactive")
    service = _make_service(docs={"agent-1": inactive})

    with pytest.raises(AppException) as exc:
        _run(service.run_flow(slug="news", user_input="test", user_id="user-1"))

    assert exc.value.status_code == 503


def test_no_endpoint_raises_503() -> None:
    no_ep = dict(_NEWS_AGENT, runtime_endpoint="")
    service = _make_service(docs={"agent-1": no_ep})

    with pytest.raises(AppException) as exc:
        _run(service.run_flow(slug="news", user_input="test", user_id="user-1"))

    assert exc.value.status_code == 503


def test_successful_flow_returns_envelope(monkeypatch) -> None:
    service = _make_service()

    async def _fake_handler(ctx: FlowContext) -> FlowResult:
        assert ctx.slug == "news"
        assert ctx.runtime_endpoint == "https://news.run.app"
        assert ctx.user_id == "user-1"
        return FlowResult(kind="markdown", data="Resultado do news")

    from app.services.agent_flows import catalog
    monkeypatch.setattr(catalog, "_FLOW_REGISTRY", {"news": _fake_handler})

    result = _run(service.run_flow(slug="news", user_input="teste", user_id="user-1"))

    assert result["status"] == "success"
    assert result["slug"] == "news"
    assert result["agent_id"] == "agent-1"
    assert result["result"]["kind"] == "markdown"
    assert result["result"]["data"] == "Resultado do news"
    assert "duration_ms" in result
