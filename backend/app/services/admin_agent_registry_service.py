from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Any

from firebase_admin import firestore

from app.core.exceptions import AppException
from app.core.firebase import get_firebase_app

_COLLECTION = "agent_registry"

_SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_HTTPS_RE = re.compile(r"^https://\S+$", re.IGNORECASE)
_LOCALHOST_RE = re.compile(r"^http://localhost(:\d+)?(/\S*)?$", re.IGNORECASE)


def _is_valid_url(value: str) -> bool:
    if not value:
        return True  # endpoint is optional (agent may not be configured yet)
    return bool(_HTTPS_RE.match(value) or _LOCALHOST_RE.match(value))


class AdminAgentRegistryService:
    def __init__(self, db_client=None) -> None:
        self.db = db_client or firestore.client(app=get_firebase_app())

    @staticmethod
    def _now_iso() -> str:
        return datetime.now(UTC).isoformat()

    @staticmethod
    def _normalize_text(value: Any) -> str:
        return str(value or "").strip()

    def _validate_slug(self, slug: str) -> str:
        normalized = self._normalize_text(slug)
        if not normalized:
            raise AppException(code="VALIDATION_ERROR", detail="Slug e obrigatorio", status_code=422, field="slug")
        if not _SLUG_RE.match(normalized):
            raise AppException(
                code="VALIDATION_ERROR",
                detail="Slug invalido. Use letras minusculas, numeros e hifens (ex: news-ia)",
                status_code=422,
                field="slug",
            )
        return normalized

    def _validate_unique_slug(self, slug: str, *, exclude_doc_id: str | None = None) -> None:
        for snapshot in self.db.collection(_COLLECTION).stream():
            raw = snapshot.to_dict() if hasattr(snapshot, "to_dict") else {}
            if not isinstance(raw, dict):
                continue
            if raw.get("slug") == slug and snapshot.id != exclude_doc_id:
                raise AppException(
                    code="VALIDATION_ERROR",
                    detail=f"Slug '{slug}' ja esta em uso",
                    status_code=409,
                    field="slug",
                )

    @staticmethod
    def _validate_endpoint(value: str) -> str:
        normalized = value.strip()
        if normalized and not _is_valid_url(normalized):
            raise AppException(
                code="VALIDATION_ERROR",
                detail="Endpoint deve ser uma URL HTTPS valida",
                status_code=422,
                field="runtime_endpoint",
            )
        return normalized

    @staticmethod
    def _to_response(doc_id: str, raw: dict[str, Any]) -> dict[str, Any]:
        endpoint = raw.get("runtime_endpoint", "")
        return {
            "id": doc_id,
            "name": raw.get("name", ""),
            "slug": raw.get("slug", ""),
            "tagline": raw.get("tagline", ""),
            "description": raw.get("description", ""),
            "features": raw.get("features") if isinstance(raw.get("features"), list) else [],
            "ctaText": raw.get("cta_text", "Iniciar conversa"),
            "icon": raw.get("icon", "bot"),
            "color": raw.get("color", "primary"),
            "status": raw.get("status", "active"),
            "runtimeEndpoint": endpoint,
            "available": bool(endpoint and endpoint.strip()),
            "createdAt": raw.get("created_at"),
            "updatedAt": raw.get("updated_at"),
            "createdBy": raw.get("created_by"),
            "updatedBy": raw.get("updated_by"),
        }

    def _get_doc_or_404(self, agent_id: str):
        normalized_id = self._normalize_text(agent_id)
        if not normalized_id:
            raise AppException(code="AGENT_NOT_FOUND", detail="Agente nao encontrado", status_code=404)

        doc_ref = self.db.collection(_COLLECTION).document(normalized_id)
        snapshot = doc_ref.get()
        if not getattr(snapshot, "exists", False):
            raise AppException(code="AGENT_NOT_FOUND", detail="Agente nao encontrado", status_code=404)
        return doc_ref, snapshot

    def list_agents(self) -> dict[str, Any]:
        items: list[dict[str, Any]] = []
        for snapshot in self.db.collection(_COLLECTION).stream():
            raw = snapshot.to_dict() if hasattr(snapshot, "to_dict") else {}
            if not isinstance(raw, dict):
                raw = {}
            items.append(self._to_response(snapshot.id, raw))

        items.sort(key=lambda item: item["name"].lower())
        return {
            "agents": items,
            "updated_at": self._now_iso(),
        }

    def get_agent(self, *, agent_id: str) -> dict[str, Any]:
        _, snapshot = self._get_doc_or_404(agent_id)
        raw = snapshot.to_dict() if hasattr(snapshot, "to_dict") else {}
        if not isinstance(raw, dict):
            raw = {}
        return {
            "agent": self._to_response(snapshot.id, raw),
            "updated_at": self._now_iso(),
        }

    def create_agent(self, *, payload: dict[str, Any], user_uid: str) -> dict[str, Any]:
        now_iso = self._now_iso()

        name = self._normalize_text(payload.get("name"))
        if not name:
            raise AppException(code="VALIDATION_ERROR", detail="Nome e obrigatorio", status_code=422, field="name")

        slug = self._validate_slug(payload.get("slug", ""))
        self._validate_unique_slug(slug)

        tagline = self._normalize_text(payload.get("tagline"))
        if not tagline:
            raise AppException(
                code="VALIDATION_ERROR", detail="Tagline e obrigatoria",
                status_code=422, field="tagline",
            )

        description = self._normalize_text(payload.get("description"))
        if not description:
            raise AppException(
                code="VALIDATION_ERROR", detail="Descricao e obrigatoria", status_code=422, field="description"
            )

        features = payload.get("features") if isinstance(payload.get("features"), list) else []
        cta_text = self._normalize_text(payload.get("cta_text")) or "Iniciar conversa"
        icon = self._normalize_text(payload.get("icon")) or "bot"
        color = self._normalize_text(payload.get("color")) or "primary"
        status = self._normalize_text(payload.get("status")).lower()
        if status not in ("active", "inactive"):
            status = "active"

        runtime_endpoint = self._validate_endpoint(self._normalize_text(payload.get("runtime_endpoint")))

        doc_ref = self.db.collection(_COLLECTION).document()
        data = {
            "id": doc_ref.id,
            "name": name,
            "slug": slug,
            "tagline": tagline,
            "description": description,
            "features": features,
            "cta_text": cta_text,
            "icon": icon,
            "color": color,
            "status": status,
            "runtime_endpoint": runtime_endpoint,
            "created_at": now_iso,
            "updated_at": now_iso,
            "created_by": user_uid,
            "updated_by": user_uid,
        }

        doc_ref.set(data)
        return self._to_response(doc_ref.id, data)

    def update_agent(self, *, agent_id: str, payload: dict[str, Any], user_uid: str) -> dict[str, Any]:
        doc_ref, snapshot = self._get_doc_or_404(agent_id)
        current = snapshot.to_dict() if hasattr(snapshot, "to_dict") else {}
        if not isinstance(current, dict):
            current = {}

        name = self._normalize_text(payload.get("name", current.get("name")))
        if not name:
            raise AppException(code="VALIDATION_ERROR", detail="Nome e obrigatorio", status_code=422, field="name")

        slug = self._validate_slug(payload.get("slug", current.get("slug", "")))
        self._validate_unique_slug(slug, exclude_doc_id=agent_id)

        tagline = self._normalize_text(payload.get("tagline", current.get("tagline")))
        if not tagline:
            raise AppException(
                code="VALIDATION_ERROR", detail="Tagline e obrigatoria",
                status_code=422, field="tagline",
            )

        description = self._normalize_text(payload.get("description", current.get("description")))
        if not description:
            raise AppException(
                code="VALIDATION_ERROR", detail="Descricao e obrigatoria", status_code=422, field="description"
            )

        features = payload.get("features", current.get("features"))
        if not isinstance(features, list):
            features = []
        cta_text = self._normalize_text(payload.get("cta_text", current.get("cta_text"))) or "Iniciar conversa"
        icon = self._normalize_text(payload.get("icon", current.get("icon"))) or "bot"
        color = self._normalize_text(payload.get("color", current.get("color"))) or "primary"
        status = self._normalize_text(payload.get("status", current.get("status"))).lower()
        if status not in ("active", "inactive"):
            status = "active"

        runtime_endpoint = self._validate_endpoint(
            self._normalize_text(payload.get("runtime_endpoint", current.get("runtime_endpoint")))
        )

        now_iso = self._now_iso()
        update_data = {
            "name": name,
            "slug": slug,
            "tagline": tagline,
            "description": description,
            "features": features,
            "cta_text": cta_text,
            "icon": icon,
            "color": color,
            "status": status,
            "runtime_endpoint": runtime_endpoint,
            "updated_at": now_iso,
            "updated_by": user_uid,
        }

        doc_ref.update(update_data)
        merged = {
            **current,
            **update_data,
            "id": agent_id,
        }
        return self._to_response(agent_id, merged)

    def delete_agent(self, *, agent_id: str) -> None:
        doc_ref, _ = self._get_doc_or_404(agent_id)
        doc_ref.delete()
