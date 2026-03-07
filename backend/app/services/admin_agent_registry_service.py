from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from firebase_admin import firestore

from app.core.exceptions import AppException
from app.core.firebase import get_firebase_app

_ALLOWED_MARKETS = {"b3", "indice", "cripto"}
_ALLOWED_STATUS = {"active", "inactive"}
_SENSITIVE_CONFIG_KEYS = {
    "api_key",
    "apikey",
    "token",
    "secret",
    "password",
    "credentials",
    "access_token",
    "refresh_token",
}


class AdminAgentRegistryService:
    def __init__(self, db_client=None) -> None:
        self.db = db_client or firestore.client(app=get_firebase_app())

    @staticmethod
    def _now_iso() -> str:
        return datetime.now(UTC).isoformat()

    @staticmethod
    def _normalize_text(value: Any) -> str:
        return str(value or "").strip()

    def _require_non_empty(self, value: Any, *, field: str, detail: str) -> str:
        normalized = self._normalize_text(value)
        if not normalized:
            raise AppException(code="VALIDATION_ERROR", detail=detail, status_code=422, field=field)
        return normalized

    def _normalize_markets(self, value: Any) -> list[str]:
        if not isinstance(value, list) or not value:
            raise AppException(
                code="VALIDATION_ERROR",
                detail="Mercados sao obrigatorios",
                status_code=422,
                field="markets",
            )

        dedup: list[str] = []
        seen: set[str] = set()
        for item in value:
            normalized = self._normalize_text(item).lower()
            if normalized not in _ALLOWED_MARKETS:
                raise AppException(
                    code="VALIDATION_ERROR",
                    detail="Mercado invalido. Use B3, indice ou cripto",
                    status_code=422,
                    field="markets",
                )
            if normalized in seen:
                continue
            seen.add(normalized)
            dedup.append("B3" if normalized == "b3" else normalized)

        if not dedup:
            raise AppException(
                code="VALIDATION_ERROR",
                detail="Mercados sao obrigatorios",
                status_code=422,
                field="markets",
            )

        return dedup

    def _normalize_status(self, value: Any) -> str:
        normalized = self._normalize_text(value).lower()
        if normalized not in _ALLOWED_STATUS:
            raise AppException(
                code="VALIDATION_ERROR",
                detail="Status invalido. Use active ou inactive",
                status_code=422,
                field="status",
            )
        return normalized

    def _sanitize_config(self, value: Any) -> dict[str, Any]:
        if value is None:
            return {}
        if not isinstance(value, dict):
            raise AppException(
                code="VALIDATION_ERROR",
                detail="config deve ser um objeto JSON",
                status_code=422,
                field="config",
            )

        def _walk(obj: Any, path: str = "config") -> Any:
            if isinstance(obj, dict):
                out: dict[str, Any] = {}
                for key, inner in obj.items():
                    key_str = str(key).strip()
                    key_normalized = key_str.lower()
                    if key_normalized in _SENSITIVE_CONFIG_KEYS:
                        raise AppException(
                            code="VALIDATION_ERROR",
                            detail="config contem chave sensivel nao permitida",
                            status_code=422,
                            field=path,
                        )
                    out[key_str] = _walk(inner, f"{path}.{key_str}")
                return out
            if isinstance(obj, list):
                return [_walk(item, f"{path}[]") for item in obj]
            return obj

        return _walk(value)

    @staticmethod
    def _to_payload(snapshot) -> dict[str, Any]:
        raw = snapshot.to_dict() if hasattr(snapshot, "to_dict") else {}
        if not isinstance(raw, dict):
            raw = {}
        raw.setdefault("id", getattr(snapshot, "id", ""))
        return raw

    def _get_doc_or_404(self, agent_id: str):
        normalized_id = self._normalize_text(agent_id)
        if not normalized_id:
            raise AppException(code="AGENT_NOT_FOUND", detail="Agente nao encontrado", status_code=404)

        doc_ref = self.db.collection("agent_configs").document(normalized_id)
        snapshot = doc_ref.get()
        if not getattr(snapshot, "exists", False):
            raise AppException(code="AGENT_NOT_FOUND", detail="Agente nao encontrado", status_code=404)
        return doc_ref, snapshot

    def list_agents(self) -> dict[str, Any]:
        items = [self._to_payload(snapshot) for snapshot in self.db.collection("agent_configs").stream()]
        items.sort(key=lambda item: self._normalize_text(item.get("name")).lower())
        return {
            "agents": items,
            "updated_at": self._now_iso(),
        }

    def get_agent(self, *, agent_id: str) -> dict[str, Any]:
        _, snapshot = self._get_doc_or_404(agent_id)
        return {
            "agent": self._to_payload(snapshot),
            "updated_at": self._now_iso(),
        }

    def create_agent(self, *, payload: dict[str, Any], user_uid: str) -> dict[str, Any]:
        now_iso = self._now_iso()
        doc_ref = self.db.collection("agent_configs").document()

        data = {
            "id": doc_ref.id,
            "name": self._require_non_empty(payload.get("name"), field="name", detail="Nome e obrigatorio"),
            "description": self._require_non_empty(
                payload.get("description"),
                field="description",
                detail="Descricao e obrigatoria",
            ),
            "type": self._require_non_empty(payload.get("type"), field="type", detail="Tipo e obrigatorio").lower(),
            "markets": self._normalize_markets(payload.get("markets")),
            "status": self._normalize_status(payload.get("status")),
            "engine_endpoint": self._require_non_empty(
                payload.get("engine_endpoint"),
                field="engine_endpoint",
                detail="engine_endpoint e obrigatorio",
            ),
            "config": self._sanitize_config(payload.get("config")),
            "created_at": now_iso,
            "updated_at": now_iso,
            "created_by": user_uid,
            "updated_by": user_uid,
        }

        doc_ref.set(data)
        return data

    def update_agent(self, *, agent_id: str, payload: dict[str, Any], user_uid: str) -> dict[str, Any]:
        doc_ref, snapshot = self._get_doc_or_404(agent_id)
        current = self._to_payload(snapshot)

        update_data = {
            "name": self._require_non_empty(
                payload.get("name", current.get("name")),
                field="name",
                detail="Nome e obrigatorio",
            ),
            "description": self._require_non_empty(
                payload.get("description", current.get("description")),
                field="description",
                detail="Descricao e obrigatoria",
            ),
            "type": self._require_non_empty(
                payload.get("type", current.get("type")),
                field="type",
                detail="Tipo e obrigatorio",
            ).lower(),
            "markets": self._normalize_markets(payload.get("markets", current.get("markets"))),
            "status": self._normalize_status(payload.get("status", current.get("status"))),
            "engine_endpoint": self._require_non_empty(
                payload.get("engine_endpoint", current.get("engine_endpoint")),
                field="engine_endpoint",
                detail="engine_endpoint e obrigatorio",
            ),
            "config": self._sanitize_config(payload.get("config", current.get("config") or {})),
            "updated_at": self._now_iso(),
            "updated_by": user_uid,
        }

        doc_ref.update(update_data)
        merged = {
            **current,
            **update_data,
            "id": current.get("id") or agent_id,
            "created_at": current.get("created_at"),
            "created_by": current.get("created_by"),
        }
        return merged

    def delete_agent(self, *, agent_id: str) -> None:
        doc_ref, _ = self._get_doc_or_404(agent_id)
        doc_ref.delete()
