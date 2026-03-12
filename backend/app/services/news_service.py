from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from firebase_admin import firestore

from app.core.firebase import get_firebase_app

LIST_FIELDS = ("title", "slug", "macrotheme", "theme", "thumbnail", "published_at", "year", "month", "day")


class NewsService:
    def __init__(self, db_client=None) -> None:
        self.db = db_client or firestore.client(app=get_firebase_app())

    def list_news(
        self,
        *,
        limit: int = 20,
        cursor: str | None = None,
        macrotheme: str | None = None,
        day: int | None = None,
        month: int | None = None,
        year: int | None = None,
    ) -> dict[str, Any]:
        query = (
            self.db.collection("news")
            .where("status", "==", "published")
            .order_by("published_at", direction=firestore.Query.DESCENDING)
        )

        if macrotheme:
            query = query.where("macrotheme", "==", macrotheme)
        if year is not None:
            query = query.where("year", "==", year)
        if month is not None:
            query = query.where("month", "==", month)
        if day is not None:
            query = query.where("day", "==", day)

        if cursor:
            cursor_dt = datetime.fromisoformat(cursor)
            query = query.where("published_at", "<", cursor_dt)

        query = query.limit(limit)

        docs = list(query.stream())
        items: list[dict[str, Any]] = []
        for doc in docs:
            data = doc.to_dict() or {}
            item = {"id": doc.id}
            for field in LIST_FIELDS:
                value = data.get(field)
                if field == "published_at" and value is not None and hasattr(value, "isoformat"):
                    value = value.isoformat()
                elif field == "published_at" and value is not None and hasattr(value, "timestamp"):
                    value = datetime.fromtimestamp(value.timestamp(), tz=UTC).isoformat()
                item[field] = value
            items.append(item)

        cursor_next = None
        if len(items) == limit and items:
            cursor_next = items[-1].get("published_at")

        return {"items": items, "cursor_next": cursor_next}

    def get_news_by_route(
        self,
        *,
        macrotheme: str,
        year: int,
        month: int,
        day: int,
        slug: str,
    ) -> dict[str, Any] | None:
        query = (
            self.db.collection("news")
            .where("macrotheme", "==", macrotheme)
            .where("year", "==", year)
            .where("month", "==", month)
            .where("day", "==", day)
            .where("slug", "==", slug)
            .where("status", "==", "published")
            .limit(1)
        )

        docs = list(query.stream())
        if not docs:
            return None

        doc = docs[0]
        data = doc.to_dict() or {}
        result: dict[str, Any] = {"id": doc.id}

        for key, value in data.items():
            if key == "status":
                continue
            if hasattr(value, "isoformat"):
                value = value.isoformat()
            elif hasattr(value, "timestamp"):
                value = datetime.fromtimestamp(value.timestamp(), tz=UTC).isoformat()
            result[key] = value

        return result
