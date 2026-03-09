"""Resolves agent runtime endpoints from the admin registry.

Reads the `agent_registry` Firestore collection to find an agent by slug
and return its runtime_endpoint URL. This is the bridge between the
flow catalog (code-defined slugs) and the admin-managed registry.
"""
from __future__ import annotations

from typing import Any

from firebase_admin import firestore

from app.core.exceptions import AppException
from app.core.firebase import get_firebase_app

_COLLECTION = "agent_registry"


class AgentConfigResolver:
    def __init__(self, db_client=None) -> None:
        self.db = db_client or firestore.client(app=get_firebase_app())

    def resolve_by_slug(self, slug: str) -> dict[str, Any]:
        """Find an agent by slug and return its config.

        Returns dict with keys: id, slug, name, runtime_endpoint, status.
        Raises AppException(404) if slug not found.
        Raises AppException(503) if endpoint not configured or agent inactive.
        """
        normalized = str(slug or "").strip().lower()
        if not normalized:
            raise AppException(
                code="AGENT_NOT_FOUND",
                detail="Agente nao encontrado",
                status_code=404,
            )

        for snapshot in self.db.collection(_COLLECTION).stream():
            raw = snapshot.to_dict() if hasattr(snapshot, "to_dict") else {}
            if not isinstance(raw, dict):
                continue
            if raw.get("slug") == normalized:
                agent_id = snapshot.id
                name = raw.get("name", "")
                status = str(raw.get("status", "")).strip().lower()
                runtime_endpoint = str(raw.get("runtime_endpoint", "")).strip()

                if status != "active":
                    raise AppException(
                        code="AGENT_UNAVAILABLE",
                        detail=f"Agente '{name or normalized}' esta inativo",
                        status_code=503,
                    )

                if not runtime_endpoint:
                    raise AppException(
                        code="AGENT_UNAVAILABLE",
                        detail=f"Agente '{name or normalized}' nao possui endpoint configurado",
                        status_code=503,
                    )

                return {
                    "id": agent_id,
                    "slug": normalized,
                    "name": name,
                    "runtime_endpoint": runtime_endpoint,
                    "status": status,
                }

        raise AppException(
            code="AGENT_NOT_FOUND",
            detail="Agente nao encontrado",
            status_code=404,
        )
