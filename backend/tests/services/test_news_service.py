from __future__ import annotations

from datetime import datetime
from unittest.mock import MagicMock

from app.services.news_service import NewsService


def _make_timestamp(iso: str):
    dt = datetime.fromisoformat(iso)
    ts = MagicMock()
    ts.isoformat.return_value = dt.isoformat()
    ts.timestamp.return_value = dt.timestamp()
    return ts


def _make_news_doc(
    *,
    doc_id: str = "news-1",
    title: str = "Titulo teste",
    slug: str = "titulo-teste",
    macrotheme: str = "macro",
    theme: str = "selic",
    status: str = "published",
    published_at: str = "2026-03-11T10:00:00+00:00",
    year: int = 2026,
    month: int = 3,
    day: int = 11,
    include_paragraphs: bool = True,
) -> MagicMock:
    data = {
        "title": title,
        "slug": slug,
        "macrotheme": macrotheme,
        "theme": theme,
        "status": status,
        "published_at": _make_timestamp(published_at),
        "thumbnail": "https://img.test/thumb.jpg",
        "year": year,
        "month": month,
        "day": day,
        "type": "news",
        "created_at": _make_timestamp("2026-03-11T09:00:00+00:00"),
    }
    if include_paragraphs:
        data["paragraphs"] = [
            {
                "text": "Paragrafo 1",
                "references": [
                    {"source_name": "Reuters", "source_logo": None, "link": "https://reuters.com", "title": "Src"},
                ],
            },
        ]
        data["title_references"] = [
            {"source_name": "Bloomberg", "source_logo": None, "link": "https://bloomberg.com", "title": "Ref"},
        ]

    doc = MagicMock()
    doc.id = doc_id
    doc.to_dict.return_value = data
    return doc


def _create_mock_db(docs: list[MagicMock] | None = None) -> MagicMock:
    db = MagicMock()
    news_col = MagicMock()

    query_mock = MagicMock()
    query_mock.where.return_value = query_mock
    query_mock.order_by.return_value = query_mock
    query_mock.limit.return_value = query_mock
    query_mock.stream.return_value = iter(docs or [])

    news_col.where.return_value = query_mock
    news_col.order_by.return_value = query_mock

    db.collection = lambda name: news_col if name == "news" else MagicMock()
    return db


class TestListNews:
    def test_empty_collection_returns_empty(self) -> None:
        db = _create_mock_db(docs=[])
        service = NewsService(db_client=db)
        result = service.list_news()
        assert result["items"] == []
        assert result["cursor_next"] is None

    def test_returns_news_items(self) -> None:
        docs = [
            _make_news_doc(doc_id="n1", title="News 1"),
            _make_news_doc(doc_id="n2", title="News 2"),
        ]
        db = _create_mock_db(docs=docs)
        service = NewsService(db_client=db)
        result = service.list_news(limit=10)

        assert len(result["items"]) == 2
        assert result["items"][0]["id"] == "n1"
        assert result["items"][0]["title"] == "News 1"
        assert result["items"][1]["id"] == "n2"

    def test_list_excludes_paragraphs(self) -> None:
        docs = [_make_news_doc(include_paragraphs=True)]
        db = _create_mock_db(docs=docs)
        service = NewsService(db_client=db)
        result = service.list_news()

        item = result["items"][0]
        assert "paragraphs" not in item
        assert "title_references" not in item

    def test_list_includes_required_fields(self) -> None:
        docs = [_make_news_doc()]
        db = _create_mock_db(docs=docs)
        service = NewsService(db_client=db)
        result = service.list_news()

        item = result["items"][0]
        expected_fields = (
            "id", "title", "slug", "macrotheme", "theme",
            "thumbnail", "published_at", "year", "month", "day",
        )
        for field in expected_fields:
            assert field in item, f"Missing field: {field}"

    def test_cursor_next_set_when_full_page(self) -> None:
        docs = [_make_news_doc(doc_id=f"n{i}") for i in range(5)]
        db = _create_mock_db(docs=docs)
        service = NewsService(db_client=db)
        result = service.list_news(limit=5)

        assert result["cursor_next"] is not None

    def test_cursor_next_none_when_partial_page(self) -> None:
        docs = [_make_news_doc(doc_id=f"n{i}") for i in range(3)]
        db = _create_mock_db(docs=docs)
        service = NewsService(db_client=db)
        result = service.list_news(limit=10)

        assert result["cursor_next"] is None

    def test_published_at_serialized_as_iso(self) -> None:
        docs = [_make_news_doc()]
        db = _create_mock_db(docs=docs)
        service = NewsService(db_client=db)
        result = service.list_news()

        published_at = result["items"][0]["published_at"]
        assert isinstance(published_at, str)
        assert "2026" in published_at


class TestGetNewsByRoute:
    def test_returns_article_by_route(self) -> None:
        docs = [_make_news_doc()]
        db = _create_mock_db(docs=docs)
        service = NewsService(db_client=db)
        result = service.get_news_by_route(
            macrotheme="macro", year=2026, month=3, day=11, slug="titulo-teste"
        )

        assert result is not None
        assert result["id"] == "news-1"
        assert result["title"] == "Titulo teste"
        assert "paragraphs" in result
        assert "title_references" in result

    def test_returns_none_when_not_found(self) -> None:
        db = _create_mock_db(docs=[])
        service = NewsService(db_client=db)
        result = service.get_news_by_route(
            macrotheme="macro", year=2026, month=3, day=11, slug="nonexistent"
        )
        assert result is None

    def test_detail_excludes_status_field(self) -> None:
        docs = [_make_news_doc()]
        db = _create_mock_db(docs=docs)
        service = NewsService(db_client=db)
        result = service.get_news_by_route(
            macrotheme="macro", year=2026, month=3, day=11, slug="titulo-teste"
        )
        assert "status" not in result

    def test_detail_serializes_timestamps(self) -> None:
        docs = [_make_news_doc()]
        db = _create_mock_db(docs=docs)
        service = NewsService(db_client=db)
        result = service.get_news_by_route(
            macrotheme="macro", year=2026, month=3, day=11, slug="titulo-teste"
        )
        assert isinstance(result["published_at"], str)
        assert isinstance(result["created_at"], str)
