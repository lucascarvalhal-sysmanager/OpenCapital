from __future__ import annotations

import math
from collections import defaultdict
from datetime import UTC, datetime
from typing import Any

from firebase_admin import firestore

from app.core.exceptions import AppException
from app.core.firebase import get_firebase_app

_SENSITIVE_KEYS = {
    "authorization",
    "api_key",
    "apikey",
    "token",
    "secret",
    "password",
    "credentials",
    "access_token",
    "refresh_token",
}


class AdminAuditLogsService:
    def __init__(self, db_client=None) -> None:
        self.db = db_client or firestore.client(app=get_firebase_app())
        self._agent_name_cache: dict[str, str] = {}
        self._user_name_cache: dict[str, str] = {}

    @staticmethod
    def _normalize_text(value: Any) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        return text or None

    @staticmethod
    def _parse_iso_datetime(value: str | None, *, field: str) -> datetime | None:
        normalized = AdminAuditLogsService._normalize_text(value)
        if not normalized:
            return None
        try:
            parsed = datetime.fromisoformat(normalized.replace("Z", "+00:00"))
        except ValueError as exc:
            raise AppException(
                code="VALIDATION_ERROR",
                detail=f"{field} invalido. Use formato ISO-8601",
                status_code=422,
                field=field,
            ) from exc
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=UTC)
        return parsed.astimezone(UTC)

    @staticmethod
    def _to_iso(value: Any) -> str:
        if isinstance(value, datetime):
            if value.tzinfo is None:
                value = value.replace(tzinfo=UTC)
            return value.astimezone(UTC).isoformat()
        text = AdminAuditLogsService._normalize_text(value)
        return text or ""

    @staticmethod
    def _sanitize_payload(value: Any) -> Any:
        if value is None or isinstance(value, (int, float, bool)):
            return value
        if isinstance(value, str):
            return value[:300] + ("..." if len(value) > 300 else "")
        if isinstance(value, dict):
            out: dict[str, Any] = {}
            for key, inner in value.items():
                key_str = str(key)
                if key_str.lower() in _SENSITIVE_KEYS:
                    out[key_str] = "[REDACTED]"
                else:
                    out[key_str] = AdminAuditLogsService._sanitize_payload(inner)
            return out
        if isinstance(value, (list, tuple, set)):
            return [AdminAuditLogsService._sanitize_payload(item) for item in value]
        return str(value)

    def _map_log(self, raw: dict[str, Any], *, doc_id: str) -> dict[str, Any]:
        timestamp = self._to_iso(raw.get("timestamp") or raw.get("created_at") or raw.get("createdAt"))
        status = self._normalize_text(raw.get("status")) or "success"
        agent_id = self._normalize_text(raw.get("agentId") or raw.get("agent_id")) or ""
        agent_slug = self._normalize_text(raw.get("agentSlug") or raw.get("agent_slug")) or ""
        user_id = self._normalize_text(raw.get("userId") or raw.get("user_id")) or ""
        return {
            "id": self._normalize_text(raw.get("id")) or doc_id,
            "timestamp": timestamp,
            "agent_id": agent_id,
            "agent_slug": agent_slug,
            "agent_name": self._resolve_agent_name(agent_id) if agent_id else agent_slug,
            "user_id": user_id,
            "user_name": self._resolve_user_name(user_id),
            "request_id": self._normalize_text(raw.get("requestId") or raw.get("request_id")) or "",
            "action": self._normalize_text(raw.get("action")) or "",
            "status": status,
            "justification": self._normalize_text(raw.get("justification")) or "",
            "input_data": self._sanitize_payload(raw.get("inputData") or raw.get("input_data")),
            "output_data": self._sanitize_payload(raw.get("outputData") or raw.get("output_data")),
            "decision": self._sanitize_payload(raw.get("decision")),
            "result": self._sanitize_payload(raw.get("result")),
            "duration_ms": raw.get("durationMs") or raw.get("duration_ms"),
            "error_detail": self._normalize_text(raw.get("errorDetail") or raw.get("error_detail")),
        }

    @staticmethod
    def _extract_token_count(value: Any) -> int:
        """Extract total token count from various formats (int, str, dict with input/output)."""
        if value is None:
            return 0
        if isinstance(value, (int, float)):
            return int(value)
        if isinstance(value, str):
            try:
                return int(value)
            except (ValueError, TypeError):
                return 0
        if isinstance(value, dict):
            total = 0
            for v in value.values():
                if isinstance(v, (int, float)):
                    total += int(v)
                elif isinstance(v, str):
                    try:
                        total += int(v)
                    except (ValueError, TypeError):
                        pass
            return total
        return 0

    def _resolve_agent_name(self, agent_id: str) -> str:
        normalized = self._normalize_text(agent_id)
        if not normalized:
            return ""
        if normalized in self._agent_name_cache:
            return self._agent_name_cache[normalized]

        name = ""
        try:
            snapshot = self.db.collection("agent_configs").document(normalized).get()
            if not getattr(snapshot, "exists", False):
                snapshot = self.db.collection("agent_registry").document(normalized).get()
            if getattr(snapshot, "exists", False):
                payload = snapshot.to_dict() if hasattr(snapshot, "to_dict") else {}
                if isinstance(payload, dict):
                    name = self._normalize_text(payload.get("name")) or ""
        except Exception:
            name = ""
        self._agent_name_cache[normalized] = name
        return name

    def _resolve_user_name(self, user_id: str) -> str:
        normalized = self._normalize_text(user_id)
        if not normalized:
            return ""
        if normalized in self._user_name_cache:
            return self._user_name_cache[normalized]

        name = ""
        try:
            snapshot = self.db.collection("users").document(normalized).get()
            if getattr(snapshot, "exists", False):
                payload = snapshot.to_dict() if hasattr(snapshot, "to_dict") else {}
                if isinstance(payload, dict):
                    name = (
                        self._normalize_text(payload.get("user_name"))
                        or self._normalize_text(payload.get("display_name"))
                        or self._normalize_text(payload.get("name"))
                        or self._normalize_text(payload.get("email"))
                        or ""
                    )
        except Exception:
            name = ""
        self._user_name_cache[normalized] = name
        return name

    def list_logs(
        self,
        *,
        page: int = 1,
        page_size: int = 20,
        agent_id: str | None = None,
        agent_slug: str | None = None,
        user_id: str | None = None,
        request_id: str | None = None,
        action: str | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
    ) -> dict[str, Any]:
        from_dt = self._parse_iso_datetime(date_from, field="date_from")
        to_dt = self._parse_iso_datetime(date_to, field="date_to")
        if from_dt and to_dt and from_dt > to_dt:
            raise AppException(
                code="VALIDATION_ERROR",
                detail="date_from nao pode ser maior que date_to",
                status_code=422,
                field="date_from",
            )

        normalized_agent = self._normalize_text(agent_id)
        normalized_slug = self._normalize_text(agent_slug)
        normalized_user = self._normalize_text(user_id)
        normalized_request = self._normalize_text(request_id)
        normalized_action = self._normalize_text(action)

        logs: list[dict[str, Any]] = []
        for snapshot in self.db.collection("audit_logs").stream():
            raw = snapshot.to_dict() if hasattr(snapshot, "to_dict") else {}
            if not isinstance(raw, dict):
                raw = {}

            mapped = self._map_log(raw, doc_id=getattr(snapshot, "id", ""))
            if normalized_agent and mapped["agent_id"] != normalized_agent:
                continue
            if normalized_slug and mapped["agent_slug"] != normalized_slug:
                continue
            if normalized_user and mapped["user_id"] != normalized_user:
                continue
            if normalized_request and mapped["request_id"] != normalized_request:
                continue
            if normalized_action and mapped["action"] != normalized_action:
                continue

            timestamp_dt = (
                self._parse_iso_datetime(mapped["timestamp"], field="timestamp")
                if mapped["timestamp"]
                else None
            )
            if from_dt and timestamp_dt and timestamp_dt < from_dt:
                continue
            if to_dt and timestamp_dt and timestamp_dt > to_dt:
                continue
            logs.append(mapped)

        logs.sort(key=lambda item: item["timestamp"], reverse=True)

        total = len(logs)
        total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
        start = (page - 1) * page_size
        end = start + page_size
        items = logs[start:end]

        return {
            "logs": items,
            "pagination": {
                "page": page,
                "page_size": page_size,
                "total": total,
                "total_pages": total_pages,
                "has_next": page < total_pages,
            },
            "filters": {
                "agent_id": normalized_agent,
                "agent_slug": normalized_slug,
                "user_id": normalized_user,
                "request_id": normalized_request,
                "action": normalized_action,
                "date_from": date_from,
                "date_to": date_to,
            },
            "updated_at": datetime.now(UTC).isoformat(),
        }

    def get_metrics(
        self,
        *,
        date_from: str | None = None,
        date_to: str | None = None,
        agent_slug: str | None = None,
    ) -> dict[str, Any]:
        from_dt = self._parse_iso_datetime(date_from, field="date_from")
        to_dt = self._parse_iso_datetime(date_to, field="date_to")
        if from_dt and to_dt and from_dt > to_dt:
            raise AppException(
                code="VALIDATION_ERROR",
                detail="date_from nao pode ser maior que date_to",
                status_code=422,
                field="date_from",
            )

        normalized_slug = self._normalize_text(agent_slug)

        total_calls = 0
        success_calls = 0
        error_calls = 0
        total_tokens = 0
        durations: list[float] = []

        # grouping accumulators
        agent_stats: dict[str, dict[str, Any]] = defaultdict(
            lambda: {"agent_name": "", "total": 0, "success": 0, "error": 0}
        )
        tokens_by_day: dict[str, int] = defaultdict(int)
        calls_by_day: dict[str, dict[str, int]] = defaultdict(
            lambda: {"total": 0, "success": 0, "error": 0}
        )
        user_stats: dict[str, dict[str, Any]] = defaultdict(
            lambda: {"user_name": "", "total_tokens": 0, "total_calls": 0}
        )

        for snapshot in self.db.collection("audit_logs").stream():
            raw = snapshot.to_dict() if hasattr(snapshot, "to_dict") else {}
            if not isinstance(raw, dict):
                raw = {}

            # resolve basic fields
            slug = (
                self._normalize_text(raw.get("agentSlug") or raw.get("agent_slug"))
                or ""
            )
            if normalized_slug and slug != normalized_slug:
                continue

            status = self._normalize_text(raw.get("status")) or "success"
            timestamp_raw = raw.get("timestamp") or raw.get("created_at") or raw.get("createdAt")
            timestamp_str = self._to_iso(timestamp_raw)
            timestamp_dt = (
                self._parse_iso_datetime(timestamp_str, field="timestamp")
                if timestamp_str
                else None
            )

            if from_dt and timestamp_dt and timestamp_dt < from_dt:
                continue
            if to_dt and timestamp_dt and timestamp_dt > to_dt:
                continue

            # --- accumulate ---
            total_calls += 1
            is_error = status == "error"
            if is_error:
                error_calls += 1
            else:
                success_calls += 1

            tokens = self._extract_token_count(raw.get("tokens"))
            if tokens > 0:
                total_tokens += tokens

            duration = raw.get("durationMs") or raw.get("duration_ms")
            if duration is not None:
                durations.append(float(duration))

            # date key
            date_key = ""
            if timestamp_dt:
                date_key = timestamp_dt.strftime("%Y-%m-%d")

            # tokens_by_day
            if date_key and tokens > 0:
                tokens_by_day[date_key] += tokens

            # calls_by_day
            if date_key:
                calls_by_day[date_key]["total"] += 1
                if is_error:
                    calls_by_day[date_key]["error"] += 1
                else:
                    calls_by_day[date_key]["success"] += 1

            # calls_by_agent
            if slug:
                agent_stats[slug]["total"] += 1
                if is_error:
                    agent_stats[slug]["error"] += 1
                else:
                    agent_stats[slug]["success"] += 1
                if not agent_stats[slug]["agent_name"]:
                    agent_id = (
                        self._normalize_text(raw.get("agentId") or raw.get("agent_id"))
                        or ""
                    )
                    agent_stats[slug]["agent_name"] = (
                        self._resolve_agent_name(agent_id) if agent_id else slug
                    )

            # top_users
            user_id = (
                self._normalize_text(raw.get("userId") or raw.get("user_id")) or ""
            )
            if user_id:
                user_stats[user_id]["total_calls"] += 1
                if tokens > 0:
                    user_stats[user_id]["total_tokens"] += tokens
                if not user_stats[user_id]["user_name"]:
                    user_stats[user_id]["user_name"] = self._resolve_user_name(user_id)

        estimated_cost_usd = total_tokens / 1_000_000 * 10.0
        avg_duration_ms = sum(durations) / len(durations) if durations else 0.0

        calls_by_agent_list = sorted(
            [
                {
                    "agent_slug": slug,
                    "agent_name": info["agent_name"],
                    "total": info["total"],
                    "success": info["success"],
                    "error": info["error"],
                }
                for slug, info in agent_stats.items()
            ],
            key=lambda x: x["total"],
            reverse=True,
        )

        tokens_by_day_list = sorted(
            [{"date": d, "tokens": t} for d, t in tokens_by_day.items()],
            key=lambda x: x["date"],
        )

        calls_by_day_list = sorted(
            [
                {
                    "date": d,
                    "total": v["total"],
                    "success": v["success"],
                    "error": v["error"],
                }
                for d, v in calls_by_day.items()
            ],
            key=lambda x: x["date"],
        )

        top_users_list = sorted(
            [
                {
                    "user_id": uid,
                    "user_name": info["user_name"],
                    "total_tokens": info["total_tokens"],
                    "total_calls": info["total_calls"],
                    "estimated_cost_usd": info["total_tokens"] / 1_000_000 * 10.0,
                }
                for uid, info in user_stats.items()
            ],
            key=lambda x: x["total_tokens"],
            reverse=True,
        )[:20]

        return {
            "summary": {
                "total_calls": total_calls,
                "success_calls": success_calls,
                "error_calls": error_calls,
                "total_tokens": total_tokens,
                "estimated_cost_usd": estimated_cost_usd,
                "avg_duration_ms": avg_duration_ms,
            },
            "calls_by_agent": calls_by_agent_list,
            "tokens_by_day": tokens_by_day_list,
            "calls_by_day": calls_by_day_list,
            "top_users": top_users_list,
            "filters": {
                "date_from": date_from,
                "date_to": date_to,
                "agent_slug": agent_slug,
            },
            "updated_at": datetime.now(UTC).isoformat(),
        }
