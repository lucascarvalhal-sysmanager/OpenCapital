from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from firebase_admin import firestore

from app.core.exceptions import AppException
from app.core.firebase import get_firebase_app

_ALLOWED_MARKETS = {"b3", "indice", "cripto"}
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


class AgentRegistryService:
    def __init__(self, db_client=None) -> None:
        self.db = db_client or firestore.client(app=get_firebase_app())

    @staticmethod
    def _now_iso() -> str:
        return datetime.now(UTC).isoformat()

    @staticmethod
    def _normalize_text(value: Any) -> str:
        return str(value or "").strip()

    def _validate_market(self, market: str | None) -> str | None:
        if market is None:
            return None

        normalized = self._normalize_text(market).lower()
        if not normalized:
            return None

        if normalized not in _ALLOWED_MARKETS:
            raise AppException(
                code="VALIDATION_ERROR",
                detail="Mercado invalido. Use B3, indice ou cripto",
                status_code=400,
                field="market",
            )

        return normalized

    @staticmethod
    def _normalize_status(value: Any) -> str:
        normalized = str(value or "").strip().lower()
        if normalized in {"active", "inactive"}:
            return normalized
        return "inactive"

    @staticmethod
    def _scrub_sensitive_config(value: Any) -> Any:
        if isinstance(value, dict):
            cleaned: dict[str, Any] = {}
            for key, inner_value in value.items():
                key_normalized = str(key).strip().lower()
                if key_normalized in _SENSITIVE_CONFIG_KEYS:
                    continue
                cleaned[str(key)] = AgentRegistryService._scrub_sensitive_config(inner_value)
            return cleaned

        if isinstance(value, list):
            return [AgentRegistryService._scrub_sensitive_config(item) for item in value]

        return value

    @staticmethod
    def _to_list(value: Any) -> list[str]:
        if not isinstance(value, list):
            return []

        items: list[str] = []
        for item in value:
            normalized = str(item or "").strip()
            if normalized:
                items.append(normalized)
        return items

    def _map_agent_card(self, doc_id: str, raw: dict[str, Any]) -> dict[str, Any]:
        return {
            "id": doc_id,
            "name": self._normalize_text(raw.get("name")) or "Agente sem nome",
            "description": self._normalize_text(raw.get("description")),
            "type": self._normalize_text(raw.get("type")).lower(),
            "markets": self._to_list(raw.get("markets")),
            "status": self._normalize_status(raw.get("status")),
        }

    def _map_agent_detail(self, doc_id: str, raw: dict[str, Any]) -> dict[str, Any]:
        base = self._map_agent_card(doc_id, raw)
        base["config"] = self._scrub_sensitive_config(raw.get("config") or {})
        base["resultMode"] = raw.get("result_mode", "markdown")
        base["rendererKey"] = raw.get("renderer_key") or None
        return base

    def list_agents(self, *, market: str | None = None, agent_type: str | None = None) -> dict[str, Any]:
        market_filter = self._validate_market(market)
        type_filter = self._normalize_text(agent_type).lower() or None

        agents: list[dict[str, Any]] = []
        for snapshot in self.db.collection("agent_configs").stream():
            raw = snapshot.to_dict() if hasattr(snapshot, "to_dict") else {}
            if not isinstance(raw, dict):
                raw = {}

            doc_id = self._normalize_text(raw.get("id") or getattr(snapshot, "id", ""))
            if not doc_id:
                continue

            mapped = self._map_agent_card(doc_id, raw)

            if market_filter:
                normalized_markets = {item.lower() for item in mapped["markets"]}
                if market_filter not in normalized_markets:
                    continue

            if type_filter and mapped["type"] != type_filter:
                continue

            agents.append(mapped)

        agents.sort(key=lambda item: item["name"].lower())

        return {
            "agents": agents,
            "filters": {
                "market": market_filter.upper() if market_filter == "b3" else market_filter,
                "type": type_filter,
            },
            "updated_at": self._now_iso(),
        }

    def get_agent(self, *, agent_id: str) -> dict[str, Any]:
        normalized_id = self._normalize_text(agent_id)
        if not normalized_id:
            raise AppException(code="AGENT_NOT_FOUND", detail="Agente nao encontrado", status_code=404)

        snapshot = self.db.collection("agent_configs").document(normalized_id).get()
        if not getattr(snapshot, "exists", False):
            raise AppException(code="AGENT_NOT_FOUND", detail="Agente nao encontrado", status_code=404)

        raw = snapshot.to_dict() if hasattr(snapshot, "to_dict") else {}
        if not isinstance(raw, dict):
            raw = {}

        mapped = self._map_agent_detail(normalized_id, raw)
        return {
            "agent": mapped,
            "updated_at": self._now_iso(),
        }
