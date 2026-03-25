from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from firebase_admin import firestore
from google.cloud.firestore_v1.base_query import FieldFilter

from app.core.firebase import get_firebase_app

LIST_FIELDS = (
    "title", "slug", "macrotheme", "theme", "thumbnail",
    "published_at", "createdAt", "priority", "year", "month", "day", "title_references",
)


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
        user_id: str | None = None,
    ) -> dict[str, Any]:
        query = (
            self.db.collection("news")
            .where(filter=FieldFilter("status", "==", "published"))
            .order_by("createdAt", direction=firestore.Query.DESCENDING)
            .order_by("priority", direction=firestore.Query.ASCENDING)
        )

        if macrotheme:
            query = query.where(filter=FieldFilter("macrotheme", "==", macrotheme))
        if year is not None:
            query = query.where(filter=FieldFilter("year", "==", year))
        if month is not None:
            query = query.where(filter=FieldFilter("month", "==", month))
        if day is not None:
            query = query.where(filter=FieldFilter("day", "==", day))

        if cursor:
            # cursor is a document ID — fetch the snapshot to use start_after
            cursor_doc = self.db.collection("news").document(cursor).get()
            if cursor_doc.exists:
                query = query.start_after(cursor_doc)

        query = query.limit(limit)

        docs = list(query.stream())
        items: list[dict[str, Any]] = []
        for doc in docs:
            data = doc.to_dict() or {}
            item = {"id": doc.id}
            for field in LIST_FIELDS:
                value = data.get(field)
                if field in ("published_at", "createdAt") and value is not None and hasattr(value, "isoformat"):
                    value = value.isoformat()
                elif field in ("published_at", "createdAt") and value is not None and hasattr(value, "timestamp"):
                    value = datetime.fromtimestamp(value.timestamp(), tz=UTC).isoformat()
                elif field == "thumbnail" and isinstance(value, dict):
                    value = value.get("url") or None
                item[field] = value
            item["like_count"] = data.get("like_count", 0) or 0
            item["liked"] = self._check_user_liked(doc.id, user_id) if user_id else False
            items.append(item)

        cursor_next = None
        if len(items) == limit and items:
            cursor_next = items[-1]["id"]

        return {"items": items, "cursor_next": cursor_next}

    def get_news_by_route(
        self,
        *,
        macrotheme: str,
        year: int,
        month: int,
        day: int,
        slug: str,
        user_id: str | None = None,
    ) -> dict[str, Any] | None:
        query = (
            self.db.collection("news")
            .where(filter=FieldFilter("macrotheme", "==", macrotheme))
            .where(filter=FieldFilter("year", "==", year))
            .where(filter=FieldFilter("month", "==", month))
            .where(filter=FieldFilter("day", "==", day))
            .where(filter=FieldFilter("slug", "==", slug))
            .where(filter=FieldFilter("status", "==", "published"))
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

        # Extract thumbnail URL from map and preserve source metadata
        if isinstance(result.get("thumbnail"), dict):
            thumb = result["thumbnail"]
            result["thumbnail_meta"] = {
                "source_name": thumb.get("source_name"),
                "source_news_url": thumb.get("source_news_url"),
            }
            result["thumbnail"] = thumb.get("url") or None

        result["like_count"] = data.get("like_count", 0) or 0
        result["liked"] = self._check_user_liked(doc.id, user_id) if user_id else False

        return result

    def toggle_like(self, *, news_id: str, user_id: str) -> dict[str, Any]:
        news_ref = self.db.collection("news").document(news_id)
        news_doc = news_ref.get()
        if not news_doc.exists:
            return None
        news_data = news_doc.to_dict() or {}
        if news_data.get("status") != "published":
            return None

        like_ref = news_ref.collection("likes").document(user_id)
        like_doc = like_ref.get()

        if like_doc.exists:
            like_ref.delete()
            news_ref.update({"like_count": firestore.Increment(-1)})
            current_count = (news_data.get("like_count", 0) or 0) - 1
            return {"liked": False, "like_count": max(current_count, 0)}
        else:
            like_ref.set({"liked_at": firestore.SERVER_TIMESTAMP})
            news_ref.update({"like_count": firestore.Increment(1)})
            current_count = (news_data.get("like_count", 0) or 0) + 1
            return {"liked": True, "like_count": current_count}

    def get_recommended_news(
        self,
        *,
        user_id: str,
        macrothemes: list[str] | None = None,
        limit: int = 4,
    ) -> dict[str, Any]:
        """Return news prioritized by user's portfolio macrothemes."""
        if not macrothemes:
            # Fallback: return most recent news
            result = self.list_news(limit=limit, user_id=user_id)
            return {
                "articles": result["items"],
                "correlated": False,
            }

        # Fetch correlated news (matching portfolio macrothemes)
        correlated: list[dict[str, Any]] = []
        seen_ids: set[str] = set()

        for theme in macrothemes:
            if len(correlated) >= limit:
                break
            result = self.list_news(
                limit=limit, macrotheme=theme, user_id=user_id,
            )
            for item in result["items"]:
                if item["id"] not in seen_ids and len(correlated) < limit:
                    seen_ids.add(item["id"])
                    correlated.append(item)

        # Fill remaining slots with recent news
        if len(correlated) < limit:
            result = self.list_news(limit=limit * 2, user_id=user_id)
            for item in result["items"]:
                if item["id"] not in seen_ids and len(correlated) < limit:
                    seen_ids.add(item["id"])
                    correlated.append(item)

        # Mark first article as featured
        if correlated:
            correlated[0]["featured"] = True

        return {
            "articles": correlated,
            "correlated": bool(macrothemes),
        }

    def _check_user_liked(self, news_id: str, user_id: str) -> bool:
        like_ref = (
            self.db.collection("news")
            .document(news_id)
            .collection("likes")
            .document(user_id)
        )
        return like_ref.get().exists
