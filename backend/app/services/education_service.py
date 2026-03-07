from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from typing import Any

from firebase_admin import firestore

from app.core.firebase import get_firebase_app

LEVEL_ORDER = {
    "iniciante": 0,
    "intermediario": 1,
    "avancado": 2,
}


class EducationService:
    def __init__(self, db_client=None) -> None:
        self.db = db_client or firestore.client(app=get_firebase_app())

    @staticmethod
    def _now() -> datetime:
        return datetime.now(UTC)

    @staticmethod
    def _to_datetime(value: Any) -> datetime | None:
        if isinstance(value, datetime):
            return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
        if isinstance(value, str) and value:
            normalized = value.replace("Z", "+00:00")
            try:
                parsed = datetime.fromisoformat(normalized)
            except ValueError:
                return None
            return parsed.astimezone(UTC) if parsed.tzinfo else parsed.replace(tzinfo=UTC)
        return None

    @staticmethod
    def _normalize_level(value: Any) -> str:
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in LEVEL_ORDER:
                return normalized
        return "iniciante"

    def _resolve_user_level(self, uid: str) -> str:
        snapshot = self.db.collection("users").document(uid).get()
        data = snapshot.to_dict() if getattr(snapshot, "exists", False) else {}
        level = data.get("trader_level") or data.get("education_profile_level")
        return self._normalize_level(level)

    @staticmethod
    def _resolve_week_start(week_start: str | None, now: datetime) -> date:
        if week_start:
            return date.fromisoformat(week_start)
        return (now - timedelta(days=now.weekday())).date()

    @staticmethod
    def _to_minutes(value: Any, default: int = 60) -> int:
        if isinstance(value, int):
            return value if value > 0 else default
        if isinstance(value, float):
            return int(value) if value > 0 else default
        if isinstance(value, str):
            try:
                parsed = int(value)
            except ValueError:
                return default
            return parsed if parsed > 0 else default
        return default

    def list_live_classes(self, *, uid: str, week_start: str | None = None) -> dict[str, Any]:
        now = self._now()
        week_start_date = self._resolve_week_start(week_start, now)
        week_end_date = week_start_date + timedelta(days=6)

        user_level = self._resolve_user_level(uid)
        max_level = LEVEL_ORDER[user_level]

        classes: list[dict[str, Any]] = []
        for snapshot in self.db.collection("education_live_classes").stream():
            raw = snapshot.to_dict()
            level = self._normalize_level(raw.get("trader_level"))
            if LEVEL_ORDER[level] > max_level:
                continue

            scheduled_at = self._to_datetime(raw.get("scheduled_at"))
            if not scheduled_at:
                continue

            scheduled_date = scheduled_at.date()
            if scheduled_date < week_start_date or scheduled_date > week_end_date:
                continue

            duration_minutes = self._to_minutes(raw.get("duration_minutes"), default=60)
            end_at = scheduled_at + timedelta(minutes=duration_minutes)

            class_id = raw.get("id") or getattr(snapshot, "id", None) or ""
            classes.append(
                {
                    "id": str(class_id),
                    "title": str(raw.get("title") or "").strip(),
                    "professor": str(raw.get("professor") or "").strip(),
                    "category": str(raw.get("category") or "").strip(),
                    "zoom_link": str(raw.get("zoom_link") or raw.get("zoomLink") or "").strip(),
                    "scheduled_at": scheduled_at.isoformat(),
                    "duration_minutes": duration_minutes,
                    "trader_level": level,
                    "is_past": now >= end_at,
                    "is_live_now": scheduled_at <= now < end_at,
                }
            )

        classes.sort(key=lambda item: item["scheduled_at"])

        return {
            "week_start": week_start_date.isoformat(),
            "week_end": week_end_date.isoformat(),
            "classes": classes,
        }
