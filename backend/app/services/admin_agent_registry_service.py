from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from firebase_admin import firestore

from app.core.exceptions import AppException
from app.core.firebase import get_firebase_app

_ALLOWED_MARKETS = {"b3", "indice", "cripto"}
_ALLOWED_STATUS = {"active", "inactive"}
_ALLOWED_INTERACTION_MODES = {"conversation", "action"}
_ALLOWED_TRANSPORT_MODES = {"request_response", "stream"}
_ALLOWED_RESULT_MODES = {"markdown", "structured_json"}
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

    def _normalize_interaction_mode(self, value: Any) -> str:
        normalized = self._normalize_text(value).lower()
        if not normalized:
            return "conversation"
        if normalized not in _ALLOWED_INTERACTION_MODES:
            raise AppException(
                code="VALIDATION_ERROR",
                detail="interaction_mode invalido. Use conversation ou action",
                status_code=422,
                field="interaction_mode",
            )
        return normalized

    def _normalize_transport_mode(self, value: Any) -> str:
        normalized = self._normalize_text(value).lower()
        if not normalized:
            return "request_response"
        if normalized not in _ALLOWED_TRANSPORT_MODES:
            raise AppException(
                code="VALIDATION_ERROR",
                detail="transport_mode invalido. Use request_response ou stream",
                status_code=422,
                field="transport_mode",
            )
        return normalized

    def _normalize_result_mode(self, value: Any) -> str:
        normalized = self._normalize_text(value).lower()
        if not normalized:
            return "markdown"
        if normalized not in _ALLOWED_RESULT_MODES:
            raise AppException(
                code="VALIDATION_ERROR",
                detail="result_mode invalido. Use markdown ou structured_json",
                status_code=422,
                field="result_mode",
            )
        return normalized

    def _validate_cross_field_rules(
        self,
        interaction_mode: str,
        transport_mode: str,
        supports_session: bool,
    ) -> None:
        if interaction_mode == "action" and supports_session:
            raise AppException(
                code="VALIDATION_ERROR",
                detail="Agentes action nao suportam sessao (supports_session deve ser false)",
                status_code=422,
                field="supports_session",
            )
        if interaction_mode == "action" and transport_mode == "stream":
            raise AppException(
                code="VALIDATION_ERROR",
                detail="Agentes action devem usar transport_mode request_response",
                status_code=422,
                field="transport_mode",
            )

    def _sanitize_input_schema(self, value: Any) -> dict[str, Any] | None:
        if value is None:
            return None
        if not isinstance(value, dict):
            raise AppException(
                code="VALIDATION_ERROR",
                detail="input_schema deve ser um objeto JSON Schema valido",
                status_code=422,
                field="input_schema",
            )
        return value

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
        # Retrocompatibilidade: engine_endpoint → runtime_endpoint
        if "engine_endpoint" in raw and "runtime_endpoint" not in raw:
            raw["runtime_endpoint"] = raw.pop("engine_endpoint")
        elif "engine_endpoint" in raw:
            raw.pop("engine_endpoint", None)
        # Defaults para docs legados
        raw.setdefault("interaction_mode", "conversation")
        raw.setdefault("transport_mode", "request_response")
        raw.setdefault("result_mode", "markdown")
        raw.setdefault("renderer_key", None)
        raw.setdefault("supports_session", True)
        raw.setdefault("input_schema", None)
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

        interaction_mode = self._normalize_interaction_mode(payload.get("interaction_mode"))
        transport_mode = self._normalize_transport_mode(payload.get("transport_mode"))
        supports_session = bool(payload.get("supports_session", False))

        self._validate_cross_field_rules(interaction_mode, transport_mode, supports_session)

        renderer_key = self._normalize_text(payload.get("renderer_key") or "")
        result_mode = self._normalize_result_mode(payload.get("result_mode"))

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
            "runtime_endpoint": self._require_non_empty(
                payload.get("runtime_endpoint"),
                field="runtime_endpoint",
                detail="runtime_endpoint e obrigatorio",
            ),
            "interaction_mode": interaction_mode,
            "transport_mode": transport_mode,
            "result_mode": result_mode,
            "renderer_key": renderer_key or None,
            "supports_session": supports_session,
            "input_schema": self._sanitize_input_schema(payload.get("input_schema")),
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

        # Retrocompatibilidade: ler engine_endpoint como runtime_endpoint
        current_runtime = current.get("runtime_endpoint") or current.get("engine_endpoint", "")

        interaction_mode = self._normalize_interaction_mode(
            payload.get("interaction_mode", current.get("interaction_mode", "conversation"))
        )
        transport_mode = self._normalize_transport_mode(
            payload.get("transport_mode", current.get("transport_mode", "request_response"))
        )
        supports_session = bool(
            payload.get("supports_session", current.get("supports_session", False))
        )

        self._validate_cross_field_rules(interaction_mode, transport_mode, supports_session)

        raw_renderer = payload.get("renderer_key", current.get("renderer_key"))
        renderer_key = self._normalize_text(raw_renderer or "")
        result_mode = self._normalize_result_mode(
            payload.get("result_mode", current.get("result_mode", "markdown"))
        )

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
            "runtime_endpoint": self._require_non_empty(
                payload.get("runtime_endpoint", current_runtime),
                field="runtime_endpoint",
                detail="runtime_endpoint e obrigatorio",
            ),
            "interaction_mode": interaction_mode,
            "transport_mode": transport_mode,
            "result_mode": result_mode,
            "renderer_key": renderer_key or None,
            "supports_session": supports_session,
            "input_schema": self._sanitize_input_schema(
                payload.get("input_schema", current.get("input_schema"))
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
