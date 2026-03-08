from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from typing import Any

import httpx
from firebase_admin import firestore

from app.core.config import get_settings
from app.core.exceptions import AppException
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

    @staticmethod
    def _require_non_empty(value: Any, *, field: str, message: str) -> str:
        normalized = str(value or "").strip()
        if not normalized:
            raise AppException(
                code="VALIDATION_ERROR",
                detail=message,
                status_code=422,
                field=field,
            )
        return normalized

    def _require_level(self, value: Any, *, field: str = "trader_level") -> str:
        normalized = str(value or "").strip().lower()
        if normalized not in LEVEL_ORDER:
            raise AppException(
                code="VALIDATION_ERROR",
                detail="Nivel do trader invalido. Use iniciante, intermediario ou avancado",
                status_code=422,
                field=field,
            )
        return normalized

    def _require_datetime_iso(self, value: Any, *, field: str = "scheduled_at") -> str:
        parsed = self._to_datetime(value)
        if not parsed:
            raise AppException(
                code="VALIDATION_ERROR",
                detail="Formato de data/hora invalido (use ISO 8601)",
                status_code=422,
                field=field,
            )
        return parsed.isoformat()

    def _require_duration_minutes(self, value: Any, *, field: str = "duration_minutes") -> int:
        duration = self._to_minutes(value, default=0)
        if duration <= 0:
            raise AppException(
                code="VALIDATION_ERROR",
                detail="Duracao deve ser maior que zero",
                status_code=422,
                field=field,
            )
        return duration

    @staticmethod
    def _require_zoom_link(value: Any, *, field: str = "zoom_link") -> str:
        normalized = str(value or "").strip()
        if not normalized.startswith("http"):
            raise AppException(
                code="VALIDATION_ERROR",
                detail="Link Zoom invalido",
                status_code=422,
                field=field,
            )
        return normalized

    @staticmethod
    def _serialize_doc(snapshot) -> dict[str, Any]:
        data = snapshot.to_dict()
        if not isinstance(data, dict):
            data = {}
        data.setdefault("id", getattr(snapshot, "id", ""))
        return data

    def _list_collection_docs(self, collection_name: str) -> list[dict[str, Any]]:
        docs = [self._serialize_doc(snapshot) for snapshot in self.db.collection(collection_name).stream()]
        docs.sort(key=lambda item: str(item.get("updated_at") or item.get("created_at") or ""), reverse=True)
        return docs

    def _get_doc_or_404(self, collection_name: str, doc_id: str, *, code: str, detail: str):
        normalized_id = doc_id.strip()
        if not normalized_id:
            raise AppException(code=code, detail=detail, status_code=404)

        doc_ref = self.db.collection(collection_name).document(normalized_id)
        snapshot = doc_ref.get()
        if not getattr(snapshot, "exists", False):
            raise AppException(code=code, detail=detail, status_code=404)
        return doc_ref, snapshot

    def list_admin_live_classes(self) -> dict[str, Any]:
        return {"classes": self._list_collection_docs("education_live_classes"), "updated_at": self._now().isoformat()}

    def create_admin_live_class(self, *, payload: dict[str, Any], user_uid: str) -> dict[str, Any]:
        title = self._require_non_empty(payload.get("title"), field="title", message="Titulo e obrigatorio")
        professor = self._require_non_empty(
            payload.get("professor"),
            field="professor",
            message="Professor e obrigatorio",
        )
        category = self._require_non_empty(payload.get("category"), field="category", message="Categoria e obrigatoria")
        zoom_link = self._require_zoom_link(payload.get("zoom_link"))
        scheduled_at = self._require_datetime_iso(payload.get("scheduled_at"))
        duration_minutes = self._require_duration_minutes(payload.get("duration_minutes"))
        trader_level = self._require_level(payload.get("trader_level"))
        now_iso = self._now().isoformat()

        doc_ref = self.db.collection("education_live_classes").document()
        data = {
            "id": doc_ref.id,
            "title": title,
            "professor": professor,
            "category": category,
            "zoom_link": zoom_link,
            "scheduled_at": scheduled_at,
            "duration_minutes": duration_minutes,
            "trader_level": trader_level,
            "is_active": bool(payload.get("is_active", True)),
            "created_at": now_iso,
            "updated_at": now_iso,
            "created_by": user_uid,
            "updated_by": user_uid,
        }
        doc_ref.set(data)
        return data

    def update_admin_live_class(self, *, class_id: str, payload: dict[str, Any], user_uid: str) -> dict[str, Any]:
        doc_ref, snapshot = self._get_doc_or_404(
            "education_live_classes",
            class_id,
            code="LIVE_CLASS_NOT_FOUND",
            detail="Aula ao vivo nao encontrada",
        )
        current = snapshot.to_dict() or {}
        update_data = {
            "title": self._require_non_empty(
                payload.get("title", current.get("title")),
                field="title",
                message="Titulo e obrigatorio",
            ),
            "professor": self._require_non_empty(
                payload.get("professor", current.get("professor")),
                field="professor",
                message="Professor e obrigatorio",
            ),
            "category": self._require_non_empty(
                payload.get("category", current.get("category")),
                field="category",
                message="Categoria e obrigatoria",
            ),
            "zoom_link": self._require_zoom_link(payload.get("zoom_link", current.get("zoom_link"))),
            "scheduled_at": self._require_datetime_iso(payload.get("scheduled_at", current.get("scheduled_at"))),
            "duration_minutes": self._require_duration_minutes(
                payload.get("duration_minutes", current.get("duration_minutes"))
            ),
            "trader_level": self._require_level(payload.get("trader_level", current.get("trader_level"))),
            "is_active": bool(payload.get("is_active", current.get("is_active", True))),
            "updated_at": self._now().isoformat(),
            "updated_by": user_uid,
        }
        doc_ref.update(update_data)
        merged = {**current, **update_data, "id": class_id}
        return merged

    def delete_admin_live_class(self, *, class_id: str) -> None:
        doc_ref, _ = self._get_doc_or_404(
            "education_live_classes",
            class_id,
            code="LIVE_CLASS_NOT_FOUND",
            detail="Aula ao vivo nao encontrada",
        )
        doc_ref.delete()

    def _validate_panda_video_id(self, panda_video_id: str) -> dict[str, Any]:
        try:
            panda_index = self._fetch_panda_videos_index()
        except Exception as exc:
            raise AppException(
                code="PANDA_VIDEO_UNAVAILABLE",
                detail="Nao foi possivel validar video na Panda API",
                status_code=503,
            ) from exc

        video_data = panda_index.get(panda_video_id)
        if not video_data:
            raise AppException(
                code="PANDA_VIDEO_NOT_FOUND",
                detail="panda_video_id nao encontrado na Panda API",
                status_code=422,
                field="panda_video_id",
            )
        return video_data

    def list_admin_videos(self) -> dict[str, Any]:
        return {"videos": self._list_collection_docs("education_videos"), "updated_at": self._now().isoformat()}

    def create_admin_video(self, *, payload: dict[str, Any], user_uid: str) -> dict[str, Any]:
        title = self._require_non_empty(payload.get("title"), field="title", message="Titulo e obrigatorio")
        description = self._require_non_empty(
            payload.get("description"),
            field="description",
            message="Descricao e obrigatoria",
        )
        category = self._require_non_empty(payload.get("category"), field="category", message="Categoria e obrigatoria")
        subject = self._require_non_empty(payload.get("subject"), field="subject", message="Assunto e obrigatorio")
        panda_video_id = self._require_non_empty(
            payload.get("panda_video_id"),
            field="panda_video_id",
            message="panda_video_id e obrigatorio",
        )
        trader_level = self._require_level(payload.get("trader_level"))
        panda_data = self._validate_panda_video_id(panda_video_id)
        now_iso = self._now().isoformat()

        doc_ref = self.db.collection("education_videos").document()
        data = {
            "id": doc_ref.id,
            "title": title,
            "description": description,
            "category": category,
            "subject": subject,
            "panda_video_id": panda_video_id,
            "embed_url": str(panda_data.get("embed_url") or "").strip(),
            "duration_seconds": self._to_int(panda_data.get("duration_seconds"), default=0),
            "thumbnail_url": str(payload.get("thumbnail_url") or "").strip(),
            "trader_level": trader_level,
            "is_active": bool(payload.get("is_active", True)),
            "created_at": now_iso,
            "updated_at": now_iso,
            "created_by": user_uid,
            "updated_by": user_uid,
        }
        doc_ref.set(data)
        return data

    def update_admin_video(self, *, video_id: str, payload: dict[str, Any], user_uid: str) -> dict[str, Any]:
        doc_ref, snapshot = self._get_doc_or_404(
            "education_videos",
            video_id,
            code="VIDEO_NOT_FOUND",
            detail="Video nao encontrado",
        )
        current = snapshot.to_dict() or {}
        panda_video_id = self._require_non_empty(
            payload.get("panda_video_id", current.get("panda_video_id")),
            field="panda_video_id",
            message="panda_video_id e obrigatorio",
        )
        panda_data = self._validate_panda_video_id(panda_video_id)

        update_data = {
            "title": self._require_non_empty(
                payload.get("title", current.get("title")),
                field="title",
                message="Titulo e obrigatorio",
            ),
            "description": self._require_non_empty(
                payload.get("description", current.get("description")),
                field="description",
                message="Descricao e obrigatoria",
            ),
            "category": self._require_non_empty(
                payload.get("category", current.get("category")),
                field="category",
                message="Categoria e obrigatoria",
            ),
            "subject": self._require_non_empty(
                payload.get("subject", current.get("subject")),
                field="subject",
                message="Assunto e obrigatorio",
            ),
            "panda_video_id": panda_video_id,
            "embed_url": str(panda_data.get("embed_url") or "").strip(),
            "duration_seconds": self._to_int(panda_data.get("duration_seconds"), default=0),
            "thumbnail_url": str(payload.get("thumbnail_url", current.get("thumbnail_url") or "")).strip(),
            "trader_level": self._require_level(payload.get("trader_level", current.get("trader_level"))),
            "is_active": bool(payload.get("is_active", current.get("is_active", True))),
            "updated_at": self._now().isoformat(),
            "updated_by": user_uid,
        }
        doc_ref.update(update_data)
        merged = {**current, **update_data, "id": video_id}
        return merged

    def delete_admin_video(self, *, video_id: str) -> None:
        doc_ref, _ = self._get_doc_or_404(
            "education_videos",
            video_id,
            code="VIDEO_NOT_FOUND",
            detail="Video nao encontrado",
        )
        doc_ref.delete()

    def list_admin_materials(self) -> dict[str, Any]:
        return {"materials": self._list_collection_docs("education_materials"), "updated_at": self._now().isoformat()}

    def create_admin_material(
        self,
        *,
        payload: dict[str, Any],
        upload_data: dict[str, Any],
        user_uid: str,
    ) -> dict[str, Any]:
        title = self._require_non_empty(payload.get("title"), field="title", message="Titulo e obrigatorio")
        description = self._require_non_empty(
            payload.get("description"),
            field="description",
            message="Descricao e obrigatoria",
        )
        category = self._require_non_empty(payload.get("category"), field="category", message="Categoria e obrigatoria")
        trader_level = self._require_level(payload.get("trader_level"))
        now_iso = self._now().isoformat()

        storage_path = str(upload_data.get("storage_path") or "").strip()
        if not storage_path:
            raise AppException(code="INVALID_FILE_PATH", detail="Caminho de arquivo invalido", status_code=422)

        doc_ref = self.db.collection("education_materials").document()
        data = {
            "id": doc_ref.id,
            "title": title,
            "description": description,
            "category": category,
            "trader_level": trader_level,
            "file_url": str(upload_data.get("file_url") or "").strip(),
            "file_path": storage_path,
            "storage_path": storage_path,
            "file_type": str(upload_data.get("file_type") or "").strip().lower(),
            "file_size": self._to_int(upload_data.get("file_size"), default=0),
            "is_active": bool(payload.get("is_active", True)),
            "created_at": now_iso,
            "updated_at": now_iso,
            "created_by": user_uid,
            "updated_by": user_uid,
        }
        doc_ref.set(data)
        return data

    def update_admin_material(
        self,
        *,
        material_id: str,
        payload: dict[str, Any],
        upload_data: dict[str, Any] | None,
        user_uid: str,
    ) -> dict[str, Any]:
        doc_ref, snapshot = self._get_doc_or_404(
            "education_materials",
            material_id,
            code="MATERIAL_NOT_FOUND",
            detail="Material nao encontrado",
        )
        current = snapshot.to_dict() or {}

        update_data = {
            "title": self._require_non_empty(
                payload.get("title", current.get("title")),
                field="title",
                message="Titulo e obrigatorio",
            ),
            "description": self._require_non_empty(
                payload.get("description", current.get("description")),
                field="description",
                message="Descricao e obrigatoria",
            ),
            "category": self._require_non_empty(
                payload.get("category", current.get("category")),
                field="category",
                message="Categoria e obrigatoria",
            ),
            "trader_level": self._require_level(payload.get("trader_level", current.get("trader_level"))),
            "is_active": bool(payload.get("is_active", current.get("is_active", True))),
            "updated_at": self._now().isoformat(),
            "updated_by": user_uid,
        }

        if upload_data:
            update_data.update(
                {
                    "file_url": str(upload_data.get("file_url") or "").strip(),
                    "file_path": str(upload_data.get("storage_path") or "").strip(),
                    "storage_path": str(upload_data.get("storage_path") or "").strip(),
                    "file_type": str(upload_data.get("file_type") or "").strip().lower(),
                    "file_size": self._to_int(upload_data.get("file_size"), default=0),
                }
            )

        doc_ref.update(update_data)
        merged = {**current, **update_data, "id": material_id}
        return merged

    def delete_admin_material(self, *, material_id: str) -> dict[str, Any]:
        doc_ref, snapshot = self._get_doc_or_404(
            "education_materials",
            material_id,
            code="MATERIAL_NOT_FOUND",
            detail="Material nao encontrado",
        )
        data = snapshot.to_dict() or {}
        doc_ref.delete()
        return data
