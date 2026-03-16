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
    like_count: int = 0,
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
        "like_count": like_count,
    }
    if include_paragraphs:
        data["paragraphs"] = [
            {
                "text": "Paragrafo 1",
                "references": [
                    {
                        "source_name": "Reuters",
                        "source_logo": None,
                        "link": "https://reuters.com",
                        "title": "Src",
                    },
                ],
            },
        ]
        data["title_references"] = [
            {
                "source_name": "Bloomberg",
                "source_logo": None,
                "link": "https://bloomberg.com",
                "title": "Ref",
            },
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


def _create_like_mock_db(
    *,
    news_doc: MagicMock | None = None,
    like_exists: bool = False,
    stream_docs: list[MagicMock] | None = None,
) -> MagicMock:
    """Create a mock DB that supports subcollection access for likes."""
    db = MagicMock()

    # News document ref mock
    news_doc_ref = MagicMock()
    if news_doc is not None:
        news_get = MagicMock()
        news_get.exists = True
        news_get.to_dict.return_value = news_doc.to_dict()
        news_doc_ref.get.return_value = news_get
    else:
        news_get = MagicMock()
        news_get.exists = False
        news_doc_ref.get.return_value = news_get

    # Like subcollection ref mock
    like_doc_ref = MagicMock()
    like_get = MagicMock()
    like_get.exists = like_exists
    like_doc_ref.get.return_value = like_get

    likes_col = MagicMock()
    likes_col.document.return_value = like_doc_ref

    news_doc_ref.collection.return_value = likes_col

    # Query mock for list/detail operations
    query_mock = MagicMock()
    query_mock.where.return_value = query_mock
    query_mock.order_by.return_value = query_mock
    query_mock.limit.return_value = query_mock
    query_mock.stream.return_value = iter(stream_docs or [])

    news_col = MagicMock()
    news_col.where.return_value = query_mock
    news_col.order_by.return_value = query_mock
    news_col.document.return_value = news_doc_ref

    db.collection.return_value = news_col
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
        assert "title_references" in item  # included for source attribution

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

    def test_list_includes_like_count(self) -> None:
        docs = [_make_news_doc(like_count=5)]
        db = _create_mock_db(docs=docs)
        service = NewsService(db_client=db)
        result = service.list_news()

        assert result["items"][0]["like_count"] == 5

    def test_list_includes_liked_false_without_user(self) -> None:
        docs = [_make_news_doc()]
        db = _create_mock_db(docs=docs)
        service = NewsService(db_client=db)
        result = service.list_news()

        assert result["items"][0]["liked"] is False

    def test_thumbnail_map_extracts_url(self) -> None:
        doc = _make_news_doc()
        # Override thumbnail with a map (real Firestore structure)
        doc.to_dict.return_value["thumbnail"] = {
            "url": "https://img.test/real-thumb.png",
            "source_name": "Reuters",
            "source_news_url": "https://reuters.com/article",
        }
        db = _create_mock_db(docs=[doc])
        service = NewsService(db_client=db)
        result = service.list_news()

        assert result["items"][0]["thumbnail"] == "https://img.test/real-thumb.png"

    def test_thumbnail_string_passes_through(self) -> None:
        doc = _make_news_doc()
        doc.to_dict.return_value["thumbnail"] = "https://img.test/simple.jpg"
        db = _create_mock_db(docs=[doc])
        service = NewsService(db_client=db)
        result = service.list_news()

        assert result["items"][0]["thumbnail"] == "https://img.test/simple.jpg"

    def test_thumbnail_none_stays_none(self) -> None:
        doc = _make_news_doc()
        doc.to_dict.return_value["thumbnail"] = None
        db = _create_mock_db(docs=[doc])
        service = NewsService(db_client=db)
        result = service.list_news()

        assert result["items"][0]["thumbnail"] is None

    def test_list_includes_liked_status_for_user(self) -> None:
        doc = _make_news_doc()
        db = _create_like_mock_db(
            news_doc=doc, like_exists=True, stream_docs=[doc],
        )
        service = NewsService(db_client=db)
        result = service.list_news(user_id="user-1")

        assert result["items"][0]["liked"] is True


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

    def test_detail_includes_like_count(self) -> None:
        docs = [_make_news_doc(like_count=3)]
        db = _create_mock_db(docs=docs)
        service = NewsService(db_client=db)
        result = service.get_news_by_route(
            macrotheme="macro", year=2026, month=3, day=11, slug="titulo-teste"
        )
        assert result["like_count"] == 3

    def test_detail_extracts_thumbnail_url_from_map(self) -> None:
        doc = _make_news_doc()
        doc.to_dict.return_value["thumbnail"] = {
            "url": "https://img.test/detail-thumb.png",
            "source_name": "Reuters",
            "source_news_url": "https://reuters.com/article",
        }
        db = _create_mock_db(docs=[doc])
        service = NewsService(db_client=db)
        result = service.get_news_by_route(
            macrotheme="macro", year=2026, month=3, day=11, slug="titulo-teste"
        )
        assert result["thumbnail"] == "https://img.test/detail-thumb.png"
        assert result["thumbnail_meta"]["source_name"] == "Reuters"
        assert result["thumbnail_meta"]["source_news_url"] == "https://reuters.com/article"

    def test_detail_thumbnail_string_no_meta(self) -> None:
        doc = _make_news_doc()
        doc.to_dict.return_value["thumbnail"] = "https://img.test/simple.jpg"
        db = _create_mock_db(docs=[doc])
        service = NewsService(db_client=db)
        result = service.get_news_by_route(
            macrotheme="macro", year=2026, month=3, day=11, slug="titulo-teste"
        )
        assert result["thumbnail"] == "https://img.test/simple.jpg"
        assert "thumbnail_meta" not in result

    def test_detail_includes_liked_false_without_user(self) -> None:
        docs = [_make_news_doc()]
        db = _create_mock_db(docs=docs)
        service = NewsService(db_client=db)
        result = service.get_news_by_route(
            macrotheme="macro", year=2026, month=3, day=11, slug="titulo-teste"
        )
        assert result["liked"] is False


class TestToggleLike:
    def test_like_creates_and_increments(self) -> None:
        news_doc = _make_news_doc(like_count=2)
        db = _create_like_mock_db(news_doc=news_doc, like_exists=False)
        service = NewsService(db_client=db)

        result = service.toggle_like(news_id="news-1", user_id="user-1")

        assert result is not None
        assert result["liked"] is True
        assert result["like_count"] == 3

    def test_unlike_removes_and_decrements(self) -> None:
        news_doc = _make_news_doc(like_count=5)
        db = _create_like_mock_db(news_doc=news_doc, like_exists=True)
        service = NewsService(db_client=db)

        result = service.toggle_like(news_id="news-1", user_id="user-1")

        assert result is not None
        assert result["liked"] is False
        assert result["like_count"] == 4

    def test_unlike_does_not_go_negative(self) -> None:
        news_doc = _make_news_doc(like_count=0)
        db = _create_like_mock_db(news_doc=news_doc, like_exists=True)
        service = NewsService(db_client=db)

        result = service.toggle_like(news_id="news-1", user_id="user-1")

        assert result["liked"] is False
        assert result["like_count"] == 0

    def test_returns_none_for_nonexistent_news(self) -> None:
        db = _create_like_mock_db(news_doc=None, like_exists=False)
        service = NewsService(db_client=db)

        result = service.toggle_like(news_id="nonexistent", user_id="user-1")

        assert result is None

    def test_returns_none_for_unpublished_news(self) -> None:
        news_doc = _make_news_doc(status="draft")
        db = _create_like_mock_db(news_doc=news_doc, like_exists=False)
        service = NewsService(db_client=db)

        result = service.toggle_like(news_id="news-1", user_id="user-1")

        assert result is None


class TestGetRecommendedNews:
    def test_no_macrothemes_returns_fallback(self) -> None:
        docs = [_make_news_doc(doc_id="n1"), _make_news_doc(doc_id="n2")]
        db = _create_mock_db(docs=docs)
        service = NewsService(db_client=db)
        result = service.get_recommended_news(user_id="u1", macrothemes=None)

        assert result["correlated"] is False
        assert len(result["articles"]) == 2

    def test_with_macrothemes_returns_correlated(self) -> None:
        docs = [_make_news_doc(doc_id="n1", macrotheme="equities")]
        db = _create_mock_db(docs=docs)
        service = NewsService(db_client=db)
        result = service.get_recommended_news(
            user_id="u1", macrothemes=["equities"], limit=4,
        )

        assert result["correlated"] is True
        assert len(result["articles"]) >= 1

    def test_first_article_marked_featured(self) -> None:
        docs = [_make_news_doc(doc_id="n1")]
        db = _create_mock_db(docs=docs)
        service = NewsService(db_client=db)
        result = service.get_recommended_news(
            user_id="u1", macrothemes=["equities"], limit=4,
        )

        if result["articles"]:
            assert result["articles"][0].get("featured") is True

    def test_empty_macrothemes_returns_correlated_false(self) -> None:
        docs = [_make_news_doc(doc_id="n1")]
        db = _create_mock_db(docs=docs)
        service = NewsService(db_client=db)
        result = service.get_recommended_news(
            user_id="u1", macrothemes=[], limit=4,
        )

        assert result["correlated"] is False


class TestCheckUserLiked:
    def test_returns_true_when_like_exists(self) -> None:
        db = _create_like_mock_db(like_exists=True)
        service = NewsService(db_client=db)

        assert service._check_user_liked("news-1", "user-1") is True

    def test_returns_false_when_no_like(self) -> None:
        db = _create_like_mock_db(like_exists=False)
        service = NewsService(db_client=db)

        assert service._check_user_liked("news-1", "user-1") is False
