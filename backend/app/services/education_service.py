from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from typing import Any

import httpx
from firebase_admin import firestore

from app.core.config import get_settings
from app.core.firebase import get_firebase_app

LEVEL_ORDER = {
    "iniciante": 0,
    "intermediario": 1,
    "avancado": 2,
}


class EducationService:
    def __init__(self, db_client=None) -> None:
        self.db = db_client or firestore.client(app=get_firebase_app())
        self.settings = get_settings()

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

    @staticmethod
    def _to_int(value: Any, default: int = 0) -> int:
        if isinstance(value, int):
            return value
        if isinstance(value, float):
            return int(value)
        if isinstance(value, str):
            try:
                return int(value)
            except ValueError:
                return default
        return default

    def _fetch_panda_videos_index(self) -> dict[str, dict[str, Any]]:
        base_url = (self.settings.panda_video_api_base_url or "").strip().rstrip("/")
        api_key = (self.settings.panda_video_api_key or "").strip()
        if not base_url or not api_key:
            raise RuntimeError("Panda Video API is not configured")

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Accept": "application/json",
        }

        response = httpx.get(f"{base_url}/videos", headers=headers, timeout=8.0)
        response.raise_for_status()
        payload = response.json()

        if isinstance(payload, list):
            raw_items = payload
        elif isinstance(payload, dict):
            raw_items = payload.get("data") or payload.get("videos") or []
        else:
            raw_items = []

        if not isinstance(raw_items, list):
            raw_items = []

        indexed: dict[str, dict[str, Any]] = {}
        for item in raw_items:
            if not isinstance(item, dict):
                continue
            panda_video_id = (
                item.get("id")
                or item.get("video_id")
                or item.get("videoId")
                or item.get("external_id")
                or item.get("externalId")
            )
            if not panda_video_id:
                continue

            panda_video_id_str = str(panda_video_id).strip()
            status = str(item.get("status") or "").strip().lower()
            embed_url = (
                item.get("embed_url")
                or item.get("embedUrl")
                or item.get("player_url")
                or item.get("playerUrl")
            )

            indexed[panda_video_id_str] = {
                "is_available": status not in {"inactive", "archived", "deleted"},
                "embed_url": str(embed_url).strip() if embed_url else "",
                "duration_seconds": self._to_int(
                    item.get("duration_seconds") or item.get("duration") or item.get("durationSeconds"),
                    default=0,
                ),
            }

        return indexed

    @staticmethod
    def _default_embed_url(panda_video_id: str) -> str:
        return f"https://player.pandavideo.com.br/embed/?v={panda_video_id}"

    def list_recorded_videos(self, *, uid: str) -> dict[str, Any]:
        user_level = self._resolve_user_level(uid)
        max_level = LEVEL_ORDER[user_level]

        videos: list[dict[str, Any]] = []
        for snapshot in self.db.collection("education_videos").stream():
            raw = snapshot.to_dict()
            if raw.get("is_active") is False:
                continue

            level = self._normalize_level(raw.get("trader_level"))
            if LEVEL_ORDER[level] > max_level:
                continue

            panda_video_id = str(raw.get("panda_video_id") or raw.get("pandaVideoId") or "").strip()
            doc_id = str(raw.get("id") or getattr(snapshot, "id", "")).strip()
            videos.append(
                {
                    "id": doc_id,
                    "title": str(raw.get("title") or "").strip(),
                    "description": str(raw.get("description") or "").strip(),
                    "category": str(raw.get("category") or "").strip(),
                    "subject": str(raw.get("subject") or "").strip(),
                    "thumbnail_url": str(raw.get("thumbnail_url") or raw.get("thumbnailUrl") or "").strip(),
                    "panda_video_id": panda_video_id,
                    "embed_url": str(raw.get("embed_url") or raw.get("embedUrl") or "").strip(),
                    "duration_seconds": self._to_int(
                        raw.get("duration_seconds") or raw.get("durationSeconds"),
                        default=0,
                    ),
                    "trader_level": level,
                    "is_available": False,
                }
            )

        videos.sort(key=lambda item: (item["category"].lower(), item["title"].lower(), item["id"]))

        try:
            panda_index = self._fetch_panda_videos_index()
        except Exception:
            return {
                "videos": [],
                "source_status": "unavailable",
                "updated_at": datetime.now(UTC).isoformat(),
            }

        matched_count = 0
        for item in videos:
            panda_video_id = item["panda_video_id"]
            panda_data = panda_index.get(panda_video_id)
            if panda_data:
                item["is_available"] = bool(panda_data.get("is_available", True))
                item["embed_url"] = (
                    panda_data.get("embed_url")
                    or item["embed_url"]
                    or self._default_embed_url(panda_video_id)
                )
                duration_seconds = self._to_int(panda_data.get("duration_seconds"), default=0)
                if duration_seconds > 0:
                    item["duration_seconds"] = duration_seconds
                matched_count += 1
            elif panda_video_id:
                item["embed_url"] = item["embed_url"] or self._default_embed_url(panda_video_id)

        if not videos:
            source_status = "ok"
        elif matched_count == len(videos):
            source_status = "ok"
        elif matched_count == 0:
            source_status = "partial"
        else:
            source_status = "partial"

        return {
            "videos": videos,
            "source_status": source_status,
            "updated_at": datetime.now(UTC).isoformat(),
        }

    @staticmethod
    def _normalize_file_type(value: Any) -> str:
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized:
                return normalized
        return "unknown"

    def _map_library_material(self, raw: dict[str, Any], doc_id: str) -> dict[str, Any]:
        title = str(raw.get("title") or "").strip() or "Material sem titulo"
        file_path = str(raw.get("file_path") or raw.get("filePath") or "").strip()
        file_type = self._normalize_file_type(raw.get("file_type") or raw.get("fileType"))
        file_size = self._to_int(raw.get("file_size") or raw.get("fileSize"), default=0)
        level = self._normalize_level(raw.get("trader_level"))

        return {
            "id": doc_id,
            "title": title,
            "description": str(raw.get("description") or "").strip(),
            "category": str(raw.get("category") or "").strip() or "geral",
            "file_type": file_type,
            "file_size": file_size if file_size > 0 else 0,
            "file_path": file_path,
            "trader_level": level,
            "is_available": bool(file_path),
        }

    def list_library_materials(self, *, uid: str) -> dict[str, Any]:
        user_level = self._resolve_user_level(uid)
        max_level = LEVEL_ORDER[user_level]

        materials: list[dict[str, Any]] = []
        for snapshot in self.db.collection("education_materials").stream():
            raw = snapshot.to_dict()
            if raw.get("is_active") is False:
                continue

            level = self._normalize_level(raw.get("trader_level"))
            if LEVEL_ORDER[level] > max_level:
                continue

            doc_id = str(raw.get("id") or getattr(snapshot, "id", "")).strip()
            materials.append(self._map_library_material(raw, doc_id))

        materials.sort(key=lambda item: (item["category"].lower(), item["title"].lower(), item["id"]))

        return {
            "materials": materials,
            "updated_at": datetime.now(UTC).isoformat(),
        }

    def get_library_material_by_id(self, *, uid: str, material_id: str) -> dict[str, Any] | None:
        normalized_id = material_id.strip()
        if not normalized_id:
            return None

        materials_payload = self.list_library_materials(uid=uid)
        for item in materials_payload["materials"]:
            if item["id"] == normalized_id:
                return item
        return None
