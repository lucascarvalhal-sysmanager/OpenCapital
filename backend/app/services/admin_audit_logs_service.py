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

    @staticmethod
    def _extract_token_components(value: Any) -> dict[str, int]:
        """Extract individual token components (prompt, candidates, thoughts) from token data."""
        result = {"prompt": 0, "candidates": 0, "thoughts": 0}
        if not isinstance(value, dict):
            return result
        for key, target in [("prompt", "prompt"), ("candidates", "candidates"), ("thoughts", "thoughts")]:
            raw = value.get(key, 0)
            if isinstance(raw, (int, float)):
                result[target] = int(raw)
            elif isinstance(raw, str):
                try:
                    result[target] = int(raw)
                except (ValueError, TypeError):
                    pass
        return result

    @staticmethod
    def _calculate_cost_usd(prompt_tokens: int, candidates_tokens: int, thoughts_tokens: int) -> float:
        """Calculate cost in USD using Gemini 2.5 Flash pricing (March/2026).

        Short context (prompt <= 128k tokens):
          Input: $0.30 / 1M tokens
          Output+Thoughts: $2.50 / 1M tokens

        Long context (prompt > 128k tokens):
          Input: $0.60 / 1M tokens
          Output+Thoughts: $5.00 / 1M tokens
        """
        if prompt_tokens <= 128_000:
            price_input = 0.30
            price_output = 2.50
        else:
            price_input = 0.60
            price_output = 5.00

        cost_input = (prompt_tokens / 1_000_000) * price_input
        cost_output = ((candidates_tokens + thoughts_tokens) / 1_000_000) * price_output
        return cost_input + cost_output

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
        total_prompt_tokens = 0
        total_candidates_tokens = 0
        total_thoughts_tokens = 0
        durations: list[float] = []

        # grouping accumulators
        agent_stats: dict[str, dict[str, Any]] = defaultdict(
            lambda: {
                "agent_name": "", "total": 0, "success": 0, "error": 0,
                "tokens": 0, "prompt_tokens": 0, "candidates_tokens": 0, "thoughts_tokens": 0,
                "durations": [],
            }
        )
        tokens_by_day: dict[str, int] = defaultdict(int)
        calls_by_day: dict[str, dict[str, int]] = defaultdict(
            lambda: {"total": 0, "success": 0, "error": 0}
        )
        user_stats: dict[str, dict[str, Any]] = defaultdict(
            lambda: {
                "user_name": "", "total_tokens": 0, "total_calls": 0,
                "prompt_tokens": 0, "candidates_tokens": 0, "thoughts_tokens": 0,
            }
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

            raw_tokens = raw.get("tokens")
            tokens = self._extract_token_count(raw_tokens)
            components = self._extract_token_components(raw_tokens)
            if tokens > 0:
                total_tokens += tokens
                total_prompt_tokens += components["prompt"]
                total_candidates_tokens += components["candidates"]
                total_thoughts_tokens += components["thoughts"]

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
                if duration is not None:
                    agent_stats[slug]["durations"].append(float(duration))
                agent_stats[slug]["total"] += 1
                if is_error:
                    agent_stats[slug]["error"] += 1
                else:
                    agent_stats[slug]["success"] += 1
                if tokens > 0:
                    agent_stats[slug]["tokens"] += tokens
                    agent_stats[slug]["prompt_tokens"] += components["prompt"]
                    agent_stats[slug]["candidates_tokens"] += components["candidates"]
                    agent_stats[slug]["thoughts_tokens"] += components["thoughts"]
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
                    user_stats[user_id]["prompt_tokens"] += components["prompt"]
                    user_stats[user_id]["candidates_tokens"] += components["candidates"]
                    user_stats[user_id]["thoughts_tokens"] += components["thoughts"]
                if not user_stats[user_id]["user_name"]:
                    user_stats[user_id]["user_name"] = self._resolve_user_name(user_id)

        estimated_cost_usd = self._calculate_cost_usd(
            total_prompt_tokens, total_candidates_tokens, total_thoughts_tokens,
        )
        avg_duration_ms = sum(durations) / len(durations) if durations else 0.0

        calls_by_agent_list = sorted(
            [
                {
                    "agent_slug": slug,
                    "agent_name": info["agent_name"],
                    "total": info["total"],
                    "success": info["success"],
                    "error": info["error"],
                    "tokens": info["tokens"],
                    "estimated_cost_usd": self._calculate_cost_usd(
                        info["prompt_tokens"], info["candidates_tokens"], info["thoughts_tokens"],
                    ),
                    "avg_duration_ms": (
                        sum(info["durations"]) / len(info["durations"])
                        if info["durations"]
                        else 0.0
                    ),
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
                    "estimated_cost_usd": self._calculate_cost_usd(
                        info["prompt_tokens"], info["candidates_tokens"], info["thoughts_tokens"],
                    ),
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

    def get_top_assets(self, *, limit: int = 20) -> dict[str, Any]:
        """Aggregate most analyzed assets from print-and-trade flow_results."""
        asset_stats: dict[str, dict[str, Any]] = defaultdict(
            lambda: {"count": 0, "decisions": defaultdict(int)}
        )

        for snapshot in self.db.collection("flow_results").stream():
            raw = snapshot.to_dict() if hasattr(snapshot, "to_dict") else {}
            if not isinstance(raw, dict):
                continue
            slug = self._normalize_text(raw.get("agentSlug") or raw.get("agent_slug")) or ""
            if slug != "print-and-trade":
                continue

            result_data = raw.get("resultData")
            if not isinstance(result_data, dict):
                continue

            # New contract: result_data.market.symbol
            market = result_data.get("market")
            symbol = None
            if isinstance(market, dict):
                symbol = self._normalize_text(market.get("symbol"))
            # Legacy: result_data.symbol
            if not symbol:
                symbol = self._normalize_text(result_data.get("symbol"))
            if not symbol:
                continue

            symbol = symbol.upper()
            asset_stats[symbol]["count"] += 1

            # Extract decision
            signal = result_data.get("signal")
            decision = None
            if isinstance(signal, dict):
                decision = self._normalize_text(signal.get("decision"))
            if not decision:
                decision = self._normalize_text(result_data.get("decision"))
            if decision:
                asset_stats[symbol]["decisions"][decision.lower()] += 1

        assets_list = sorted(
            [
                {
                    "symbol": symbol,
                    "count": info["count"],
                    "decisions": dict(info["decisions"]),
                }
                for symbol, info in asset_stats.items()
            ],
            key=lambda x: x["count"],
            reverse=True,
        )[:limit]

        return {
            "assets": assets_list,
            "total_unique": len(asset_stats),
            "updated_at": datetime.now(UTC).isoformat(),
        }

    def get_accuracy(self) -> dict[str, Any]:
        # --- flow_results: feedback / accuracy ---
        flow_stats: dict[str, dict[str, Any]] = defaultdict(
            lambda: {
                "agent_id": "",
                "total_results": 0,
                "total_with_feedback": 0,
                "hits": 0,
                "misses": 0,
                "ratings": [],
            }
        )

        for snapshot in self.db.collection("flow_results").stream():
            raw = snapshot.to_dict() if hasattr(snapshot, "to_dict") else {}
            if not isinstance(raw, dict):
                raw = {}

            slug = (
                self._normalize_text(raw.get("agentSlug") or raw.get("agent_slug"))
                or ""
            )
            if not slug:
                continue

            flow_stats[slug]["total_results"] += 1

            if not flow_stats[slug]["agent_id"]:
                flow_stats[slug]["agent_id"] = (
                    self._normalize_text(raw.get("agentId") or raw.get("agent_id"))
                    or ""
                )

            feedback = raw.get("feedback")
            if isinstance(feedback, dict):
                flow_stats[slug]["total_with_feedback"] += 1
                outcome = self._normalize_text(feedback.get("outcome"))
                if outcome == "hit":
                    flow_stats[slug]["hits"] += 1
                elif outcome == "miss":
                    flow_stats[slug]["misses"] += 1
                rating = feedback.get("rating")
                if rating is not None:
                    try:
                        flow_stats[slug]["ratings"].append(float(rating))
                    except (ValueError, TypeError):
                        pass

        # --- audit_logs: success / error rate ---
        call_stats: dict[str, dict[str, Any]] = defaultdict(
            lambda: {
                "agent_id": "",
                "success_calls": 0,
                "error_calls": 0,
            }
        )

        for snapshot in self.db.collection("audit_logs").stream():
            raw = snapshot.to_dict() if hasattr(snapshot, "to_dict") else {}
            if not isinstance(raw, dict):
                raw = {}

            slug = (
                self._normalize_text(raw.get("agentSlug") or raw.get("agent_slug"))
                or ""
            )
            if not slug:
                continue

            status = self._normalize_text(raw.get("status")) or "success"
            if status == "error":
                call_stats[slug]["error_calls"] += 1
            else:
                call_stats[slug]["success_calls"] += 1

            if not call_stats[slug]["agent_id"]:
                call_stats[slug]["agent_id"] = (
                    self._normalize_text(raw.get("agentId") or raw.get("agent_id"))
                    or ""
                )

        # --- news likes: klarifeed feedback ---
        klarifeed_slug = "klarifeed-assistant"
        total_news = 0
        total_likes = 0
        for snapshot in self.db.collection("news").stream():
            raw = snapshot.to_dict() if hasattr(snapshot, "to_dict") else {}
            if not isinstance(raw, dict):
                continue
            if raw.get("status") != "published":
                continue
            total_news += 1
            like_count = raw.get("like_count", 0) or 0
            if like_count > 0:
                total_likes += like_count

        if total_news > 0:
            fs = flow_stats[klarifeed_slug]
            fs["total_results"] += total_news
            fs["total_with_feedback"] += total_likes
            fs["hits"] += total_likes

        # --- merge both datasets ---
        all_slugs = set(flow_stats.keys()) | set(call_stats.keys())
        agents: list[dict[str, Any]] = []

        summary_total_results = 0
        summary_total_with_feedback = 0
        summary_total_hits = 0
        summary_total_misses = 0
        summary_all_ratings: list[float] = []
        summary_total_calls = 0
        summary_success_calls = 0
        summary_error_calls = 0

        for slug in all_slugs:
            fs = flow_stats[slug]
            cs = call_stats[slug]

            total_results = fs["total_results"]
            total_with_feedback = fs["total_with_feedback"]
            hits = fs["hits"]
            misses = fs["misses"]
            ratings = fs["ratings"]

            accuracy_pct: float | None = (
                (hits / (hits + misses)) * 100 if (hits + misses) > 0 else None
            )
            avg_rating: float | None = (
                sum(ratings) / len(ratings) if ratings else None
            )
            feedback_rate_pct = (
                (total_with_feedback / total_results) * 100
                if total_results > 0
                else 0.0
            )

            sc = cs["success_calls"]
            ec = cs["error_calls"]
            tc = sc + ec
            success_rate_pct: float | None = (
                (sc / tc) * 100 if tc > 0 else None
            )

            agent_id = fs["agent_id"] or cs["agent_id"]
            agent_name = (
                self._resolve_agent_name(agent_id) if agent_id else slug
            )

            agents.append(
                {
                    "agent_slug": slug,
                    "agent_name": agent_name,
                    "total_results": total_results,
                    "total_with_feedback": total_with_feedback,
                    "hits": hits,
                    "misses": misses,
                    "accuracy_pct": accuracy_pct,
                    "avg_rating": avg_rating,
                    "feedback_rate_pct": feedback_rate_pct,
                    "total_calls": tc,
                    "success_calls": sc,
                    "error_calls": ec,
                    "success_rate_pct": success_rate_pct,
                }
            )

            # summary accumulators
            summary_total_results += total_results
            summary_total_with_feedback += total_with_feedback
            summary_total_hits += hits
            summary_total_misses += misses
            summary_all_ratings.extend(ratings)
            summary_total_calls += tc
            summary_success_calls += sc
            summary_error_calls += ec

        agents.sort(key=lambda x: x["total_calls"], reverse=True)

        overall_accuracy_pct: float | None = (
            (summary_total_hits / (summary_total_hits + summary_total_misses)) * 100
            if (summary_total_hits + summary_total_misses) > 0
            else None
        )
        overall_avg_rating: float | None = (
            sum(summary_all_ratings) / len(summary_all_ratings)
            if summary_all_ratings
            else None
        )
        overall_success_rate_pct: float | None = (
            (summary_success_calls / summary_total_calls) * 100
            if summary_total_calls > 0
            else None
        )

        return {
            "agents": agents,
            "summary": {
                "total_results": summary_total_results,
                "total_with_feedback": summary_total_with_feedback,
                "total_hits": summary_total_hits,
                "total_misses": summary_total_misses,
                "overall_accuracy_pct": overall_accuracy_pct,
                "overall_avg_rating": overall_avg_rating,
                "total_calls": summary_total_calls,
                "overall_success_rate_pct": overall_success_rate_pct,
            },
            "updated_at": datetime.now(UTC).isoformat(),
        }
