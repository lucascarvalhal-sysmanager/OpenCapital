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


_SAMPLE_NEWS_LIST = {
    "items": [
        {
            "id": "news-1",
            "title": "B3 sobe 2.5%",
            "slug": "b3-sobe-25",
            "macrotheme": "equities",
            "theme": "b3",
            "thumbnail": "https://img.test/thumb.jpg",
            "published_at": "2026-03-11T10:00:00+00:00",
            "year": 2026,
            "month": 3,
            "day": 11,
        }
    ],
    "cursor_next": None,
}

_SAMPLE_NEWS_DETAIL = {
    "id": "news-1",
    "title": "B3 sobe 2.5%",
    "slug": "b3-sobe-25",
    "macrotheme": "equities",
    "theme": "b3",
    "thumbnail": "https://img.test/thumb.jpg",
    "published_at": "2026-03-11T10:00:00+00:00",
    "year": 2026,
    "month": 3,
    "day": 11,
    "paragraphs": [{"text": "Texto", "references": []}],
    "title_references": [],
    "type": "news",
    "created_at": "2026-03-11T09:00:00+00:00",
}


class _DummyNewsService:
    def list_news(self, **kwargs):
        return _SAMPLE_NEWS_LIST

    def get_news_by_route(self, **kwargs):
        if kwargs.get("slug") == "not-found":
            return None
        return _SAMPLE_NEWS_DETAIL

    def toggle_like(self, **kwargs):
        if kwargs.get("news_id") == "not-found":
            return None
        return {"liked": True, "like_count": 1}

    def get_recommended_news(self, **kwargs):
        return {
            "articles": _SAMPLE_NEWS_LIST["items"],
            "correlated": True,
        }


class _DummyPluggyService:
    def get_portfolio_macrothemes(self, user_id: str):
        return ["equities", "fixed-income"]


def test_list_news_works_without_auth(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.api.v1 import news_router as module

    monkeypatch.setattr(module, "get_news_service", lambda: _DummyNewsService())

    resp = client.get("/api/v1/news")
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert "items" in data
    assert len(data["items"]) == 1


def test_news_detail_works_without_auth(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.api.v1 import news_router as module

    monkeypatch.setattr(module, "get_news_service", lambda: _DummyNewsService())

    resp = client.get("/api/v1/news/equities/2026/3/11/b3-sobe-25")
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["id"] == "news-1"


def test_like_still_requires_auth(client: TestClient) -> None:
    resp = client.post("/api/v1/news/news-1/like")
    assert resp.status_code in (401, 403)


def test_recommended_still_requires_auth(client: TestClient) -> None:
    resp = client.get("/api/v1/news/recommended")
    assert resp.status_code == 401


def test_list_news_default(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import news_router as module

    _patch_auth(monkeypatch, role="trader")
    monkeypatch.setattr(module, "get_news_service", lambda: _DummyNewsService())

    resp = client.get("/api/v1/news", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert "items" in data
    assert len(data["items"]) == 1
    assert data["items"][0]["title"] == "B3 sobe 2.5%"
    assert data["cursor_next"] is None


def test_list_news_with_filters(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import news_router as module

    _patch_auth(monkeypatch, role="trader")
    monkeypatch.setattr(module, "get_news_service", lambda: _DummyNewsService())

    resp = client.get(
        "/api/v1/news?macrotheme=equities&year=2026&month=3&day=11&limit=10",
        headers=auth_headers,
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert "items" in data


def test_get_news_detail(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import news_router as module

    _patch_auth(monkeypatch, role="trader")
    monkeypatch.setattr(module, "get_news_service", lambda: _DummyNewsService())

    resp = client.get("/api/v1/news/equities/2026/3/11/b3-sobe-25", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["id"] == "news-1"
    assert "paragraphs" in data
    assert "title_references" in data


def test_get_news_detail_not_found(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import news_router as module

    _patch_auth(monkeypatch, role="trader")
    monkeypatch.setattr(module, "get_news_service", lambda: _DummyNewsService())

    resp = client.get("/api/v1/news/equities/2026/3/11/not-found", headers=auth_headers)
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "NEWS_NOT_FOUND"


def test_news_accessible_by_admin(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import news_router as module

    _patch_auth(monkeypatch, role="admin")
    monkeypatch.setattr(module, "get_news_service", lambda: _DummyNewsService())

    resp = client.get("/api/v1/news", headers=auth_headers)
    assert resp.status_code == 200


def test_news_response_structure(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import news_router as module

    _patch_auth(monkeypatch, role="trader")
    monkeypatch.setattr(module, "get_news_service", lambda: _DummyNewsService())

    resp = client.get("/api/v1/news", headers=auth_headers)
    body = resp.json()
    assert "data" in body
    assert "meta" in body
    assert "request_id" in body["meta"]
    assert "timestamp" in body["meta"]


def test_toggle_like_requires_auth(client: TestClient) -> None:
    response = client.post("/api/v1/news/news-1/like")
    assert response.status_code in (401, 403)


def test_toggle_like_returns_201_when_liked(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import news_router as module

    _patch_auth(monkeypatch, role="trader")
    monkeypatch.setattr(module, "get_news_service", lambda: _DummyNewsService())

    resp = client.post("/api/v1/news/news-1/like", headers=auth_headers)
    assert resp.status_code == 201
    data = resp.json()["data"]
    assert data["liked"] is True
    assert data["like_count"] == 1


def test_toggle_like_returns_200_when_unliked(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import news_router as module

    class _UnlikeService(_DummyNewsService):
        def toggle_like(self, **kwargs):
            return {"liked": False, "like_count": 0}

    _patch_auth(monkeypatch, role="trader")
    monkeypatch.setattr(module, "get_news_service", lambda: _UnlikeService())

    resp = client.post("/api/v1/news/news-1/like", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["liked"] is False


def test_toggle_like_not_found(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import news_router as module

    _patch_auth(monkeypatch, role="trader")
    monkeypatch.setattr(module, "get_news_service", lambda: _DummyNewsService())

    resp = client.post("/api/v1/news/not-found/like", headers=auth_headers)
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "NEWS_NOT_FOUND"


def test_recommended_news_returns_articles(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    from app.api.v1 import news_router as module

    _patch_auth(monkeypatch, role="trader")
    monkeypatch.setattr(module, "get_news_service", lambda: _DummyNewsService())
    monkeypatch.setattr(module, "_get_pluggy_service", lambda: _DummyPluggyService())

    resp = client.get("/api/v1/news/recommended", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert "articles" in data
    assert data["correlated"] is True
    assert len(data["articles"]) >= 1


def test_recommended_news_requires_auth_existing(client: TestClient) -> None:
    resp = client.get("/api/v1/news/recommended")
    assert resp.status_code == 401
