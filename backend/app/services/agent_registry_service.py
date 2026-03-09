from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from firebase_admin import firestore

from app.core.exceptions import AppException
from app.core.firebase import get_firebase_app

_COLLECTION = "agent_registry"


class AgentRegistryService:
    """Trader-facing read-only service for the agent registry."""

    def __init__(self, db_client=None) -> None:
        self.db = db_client or firestore.client(app=get_firebase_app())

    @staticmethod
    def _now_iso() -> str:
        return datetime.now(UTC).isoformat()

    @staticmethod
    def _normalize_text(value: Any) -> str:
        return str(value or "").strip()

    @staticmethod
    def _to_card(doc_id: str, raw: dict[str, Any]) -> dict[str, Any]:
        endpoint = str(raw.get("runtime_endpoint") or "").strip()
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
            "available": bool(endpoint),
        }

    def list_agents(self) -> dict[str, Any]:
        items: list[dict[str, Any]] = []
        for snapshot in self.db.collection(_COLLECTION).stream():
            raw = snapshot.to_dict() if hasattr(snapshot, "to_dict") else {}
            if not isinstance(raw, dict):
                raw = {}

            status = str(raw.get("status") or "").strip().lower()
            if status != "active":
                continue

            items.append(self._to_card(snapshot.id, raw))

        items.sort(key=lambda item: item["name"].lower())
        return {
            "agents": items,
            "updated_at": self._now_iso(),
        }

    def get_agent_by_slug(self, *, slug: str) -> dict[str, Any]:
        normalized = self._normalize_text(slug).lower()
        if not normalized:
            raise AppException(code="AGENT_NOT_FOUND", detail="Agente nao encontrado", status_code=404)

        for snapshot in self.db.collection(_COLLECTION).stream():
            raw = snapshot.to_dict() if hasattr(snapshot, "to_dict") else {}
            if not isinstance(raw, dict):
                continue
            if str(raw.get("slug") or "").strip().lower() == normalized:
                return {
                    "agent": self._to_card(snapshot.id, raw),
                    "updated_at": self._now_iso(),
                }

        raise AppException(code="AGENT_NOT_FOUND", detail="Agente nao encontrado", status_code=404)
