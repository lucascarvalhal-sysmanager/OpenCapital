from __future__ import annotations

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def auth_headers() -> dict[str, str]:
    return {
        "Authorization": "Bearer token",
        "Origin": "http://localhost:3000",
        "X-CSRF-Token": "csrf-token",
    }


def _patch_auth(monkeypatch: pytest.MonkeyPatch, *, role: str = "trader") -> None:
    from app.core import security

    def _fake_verify_id_token(_: str, check_revoked: bool = True) -> dict:
        assert check_revoked is True
        return {
            "uid": "uid-trader-1",
            "email": "trader@example.com",
            "role": role,
            "subscription": "active",
            "must_change_password": False,
        }

    monkeypatch.setattr(security, "get_firebase_app", lambda: None)
    monkeypatch.setattr(security.auth, "verify_id_token", _fake_verify_id_token)


class _DummyFlowService:
    async def run_flow(self, **kwargs):
        slug = kwargs.get("slug", "")
        if slug == "unknown-agent":
            from app.core.exceptions import AppException
            raise AppException(code="AGENT_NOT_FOUND", detail="Agente nao suportado", status_code=404)
        return {
            "agent_id": "agent-1",
            "slug": slug,
            "name": "Test Agent",
            "result": {"kind": "markdown", "data": "resultado", "renderer_key": None},
            "session_id": None,
            "status": "success",
            "duration_ms": 42,
        }


def test_run_flow_rejects_non_trader(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    _patch_auth(monkeypatch, role="admin")

    resp = client.post(
        "/api/v1/agents/news/run",
        headers=auth_headers,
        json={"input": "test"},
    )
    assert resp.status_code == 403


def test_run_flow_success(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import agent_flow_router as module

    _patch_auth(monkeypatch, role="trader")
    monkeypatch.setattr(module, "get_agent_flow_service", lambda: _DummyFlowService())

    resp = client.post(
        "/api/v1/agents/news/run",
        headers=auth_headers,
        json={"input": "analise as noticias"},
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["slug"] == "news"
    assert data["status"] == "success"
    assert data["result"]["kind"] == "markdown"


def test_run_flow_unknown_slug(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import agent_flow_router as module

    _patch_auth(monkeypatch, role="trader")
    monkeypatch.setattr(module, "get_agent_flow_service", lambda: _DummyFlowService())

    resp = client.post(
        "/api/v1/agents/unknown-agent/run",
        headers=auth_headers,
        json={"input": "test"},
    )
    assert resp.status_code == 404
