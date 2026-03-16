from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any

from firebase_admin import firestore
from google.cloud.firestore_v1.base_query import FieldFilter

from app.core.exceptions import AppException
from app.core.firebase import get_firebase_app
from app.services.pluggy_service import PluggyService

DEFAULT_BASE_CAPITAL_CENTS = 10_000_000  # R$ 100.000,00
DEFAULT_CDI_DAILY_RATE = 0.0004
MAX_SERIES_DAYS = 366


@dataclass(slots=True)
class OperationPoint:
    operation_date: date
    pnl_cents: int


class DashboardService:
    def __init__(self, db_client=None, pluggy_service: PluggyService | None = None) -> None:
        self.db = db_client or firestore.client(app=get_firebase_app())
        self._pluggy = pluggy_service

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
    def _to_cents(value: Any) -> int:
        if isinstance(value, int):
            return value
        if isinstance(value, float):
            return int(round(value * 100))
        if isinstance(value, str):
            try:
                return int(round(float(value) * 100))
            except ValueError:
                return 0
        return 0

    def _fetch_operations(self, uid: str) -> list[dict[str, Any]]:
        query = self.db.collection("operations").where(filter=FieldFilter("user_id", "==", uid))
        return [doc.to_dict() for doc in query.stream()]

    def _fetch_recommendations(self, uid: str) -> list[dict[str, Any]]:
        query = self.db.collection("recommendations").where(filter=FieldFilter("user_id", "==", uid))
        return [doc.to_dict() for doc in query.stream()]

    @staticmethod
    def _resolve_period_start(period: str, now: datetime) -> date | None:
        if period == "7d":
            return (now - timedelta(days=6)).date()
        if period == "30d":
            return (now - timedelta(days=29)).date()
        if period == "90d":
            return (now - timedelta(days=89)).date()
        if period == "ytd":
            return date(year=now.year, month=1, day=1)
        if period == "all":
            return None
        raise AppException(
            code="VALIDATION_ERROR",
            detail="Unsupported period value",
            status_code=422,
            field="period",
        )

    def _normalize_operations(
        self,
        *,
        operations: list[dict[str, Any]],
        period_start: date | None,
    ) -> list[OperationPoint]:
        points: list[OperationPoint] = []

        for operation in operations:
            raw_ts = operation.get("timestamp") or operation.get("created_at")
            parsed_ts = self._to_datetime(raw_ts)
            if not parsed_ts:
                continue

            operation_date = parsed_ts.date()
            if period_start and operation_date < period_start:
                continue

            pnl_source = operation.get("pnl", operation.get("p_l"))
            pnl_cents = self._to_cents(pnl_source)
            points.append(OperationPoint(operation_date=operation_date, pnl_cents=pnl_cents))

        return sorted(points, key=lambda item: item.operation_date)

    @staticmethod
    def _normalize_text(value: Any) -> str:
        if not isinstance(value, str):
            return ""
        return value.strip().lower()

    def _coerce_operation_timestamp(self, operation: dict[str, Any]) -> datetime | None:
        raw_ts = operation.get("timestamp") or operation.get("created_at")
        return self._to_datetime(raw_ts)

    def _normalize_operation_history_item(self, operation: dict[str, Any]) -> dict[str, Any] | None:
        parsed_ts = self._coerce_operation_timestamp(operation)
        if not parsed_ts:
            return None

        entry_raw = (
            operation.get("entry_price")
            or operation.get("entry")
            or operation.get("entry_price_cents")
            or operation.get("entry_cents")
        )
        exit_raw = (
            operation.get("exit_price")
            or operation.get("exit")
            or operation.get("exit_price_cents")
            or operation.get("exit_cents")
        )
        pnl_raw = operation.get("pnl", operation.get("p_l", operation.get("pnl_cents")))

        return {
            "operation_id": (
                self._normalize_text(operation.get("operation_id"))
                or self._normalize_text(operation.get("id"))
            ),
            "timestamp": parsed_ts.isoformat(),
            "asset": str(operation.get("asset") or operation.get("ativo") or "").strip().upper(),
            "market": self._normalize_text(operation.get("market") or operation.get("mercado")),
            "entry_price_cents": self._to_cents(entry_raw),
            "exit_price_cents": self._to_cents(exit_raw),
            "volume": float(operation.get("volume") or 0),
            "pnl_cents": self._to_cents(pnl_raw),
        }

    @staticmethod
    def _iter_date_range(start_date: date, end_date: date) -> list[date]:
        total_days = (end_date - start_date).days + 1
        if total_days > MAX_SERIES_DAYS:
            start_date = end_date - timedelta(days=MAX_SERIES_DAYS - 1)
            total_days = MAX_SERIES_DAYS
        return [start_date + timedelta(days=offset) for offset in range(total_days)]

    def _pluggy_extras(self, uid: str) -> dict[str, Any]:
        """Fetch Pluggy balance and last sync; returns empty dict when unavailable."""
        if not self._pluggy:
            return {}
        balance = self._pluggy.get_pluggy_balance_cents(uid)
        sync_at = self._pluggy.get_last_sync_at(uid)
        return {
            "pluggy_balance_cents": balance,
            "last_pluggy_sync_at": sync_at,
        }

    def get_performance(self, *, uid: str, period: str) -> dict[str, Any]:
        now = self._now()
        period_start = self._resolve_period_start(period, now)

        operations = self._fetch_operations(uid=uid)
        points = self._normalize_operations(operations=operations, period_start=period_start)
        pluggy = self._pluggy_extras(uid)
        if not points:
            return {
                "kpis": {
                    "total_return_pct": 0.0,
                    "vs_cdi_multiple": 0.0,
                    "current_balance_cents": DEFAULT_BASE_CAPITAL_CENTS,
                },
                "series": [],
                "period": period,
                "empty_state": True,
                "updated_at": now.isoformat(),
                **pluggy,
            }

        pnl_by_day: dict[date, int] = defaultdict(int)
        for point in points:
            pnl_by_day[point.operation_date] += point.pnl_cents

        start_date = period_start or points[0].operation_date
        end_date = points[-1].operation_date
        timeline = self._iter_date_range(start_date=start_date, end_date=end_date)

        cumulative_pnl_cents = 0
        cumulative_cdi_factor = 1.0
        series: list[dict[str, Any]] = []

        for series_date in timeline:
            cumulative_pnl_cents += pnl_by_day.get(series_date, 0)
            portfolio_return = cumulative_pnl_cents / DEFAULT_BASE_CAPITAL_CENTS
            cumulative_cdi_factor *= 1 + DEFAULT_CDI_DAILY_RATE
            cdi_return = cumulative_cdi_factor - 1

            series.append(
                {
                    "date": series_date.isoformat(),
                    "portfolio_return_pct": round(portfolio_return * 100, 4),
                    "cdi_return_pct": round(cdi_return * 100, 4),
                }
            )

        total_return = cumulative_pnl_cents / DEFAULT_BASE_CAPITAL_CENTS
        cdi_return_total = cumulative_cdi_factor - 1
        vs_cdi_multiple = total_return / cdi_return_total if cdi_return_total > 0 else 0.0

        return {
            "kpis": {
                "total_return_pct": round(total_return * 100, 4),
                "vs_cdi_multiple": round(vs_cdi_multiple, 4),
                "current_balance_cents": DEFAULT_BASE_CAPITAL_CENTS + cumulative_pnl_cents,
            },
            "series": series,
            "period": period,
            "empty_state": False,
            "updated_at": now.isoformat(),
            **pluggy,
        }

    def _fetch_pluggy_transactions_as_history(
        self,
        uid: str,
        period_start: date | None,
    ) -> list[dict[str, Any]]:
        """Convert Pluggy investment transactions into history items."""
        if not self._pluggy:
            return []
        txns = self._pluggy.list_transactions(uid)
        items: list[dict[str, Any]] = []
        _PLUGGY_MARKET = {"BUY": "b3", "SELL": "b3", "TAX": "b3", "TRANSFER": "b3"}
        for txn in txns:
            raw_date = txn.get("date") or txn.get("trade_date")
            parsed = self._to_datetime(raw_date)
            if not parsed:
                continue
            if period_start and parsed.date() < period_start:
                continue
            amount = txn.get("amount", 0) or 0
            items.append({
                "operation_id": txn.get("id", ""),
                "timestamp": parsed.isoformat(),
                "asset": str(txn.get("description") or "").strip().upper(),
                "market": _PLUGGY_MARKET.get(txn.get("type", ""), "b3"),
                "entry_price_cents": 0,
                "exit_price_cents": 0,
                "volume": float(txn.get("quantity", 0) or 0),
                "pnl_cents": self._to_cents(amount),
                "source": "pluggy",
            })
        return items

    def get_history(
        self,
        *,
        uid: str,
        period: str,
        market: str | None,
        asset: str | None,
        page: int,
        page_size: int,
    ) -> dict[str, Any]:
        now = self._now()
        period_start = self._resolve_period_start(period, now)
        normalized_market = self._normalize_text(market)
        normalized_asset = self._normalize_text(asset)

        operations = self._fetch_operations(uid=uid)
        items: list[dict[str, Any]] = []

        for operation in operations:
            normalized = self._normalize_operation_history_item(operation)
            if not normalized:
                continue

            op_datetime = self._to_datetime(normalized["timestamp"])
            if not op_datetime:
                continue

            if period_start and op_datetime.date() < period_start:
                continue
            if normalized_market and normalized["market"] != normalized_market:
                continue
            if normalized_asset and normalized_asset not in self._normalize_text(normalized["asset"]):
                continue

            items.append(normalized)

        # Merge Pluggy transactions
        pluggy_items = self._fetch_pluggy_transactions_as_history(uid, period_start)
        for pi in pluggy_items:
            if normalized_market and pi["market"] != normalized_market:
                continue
            if normalized_asset and normalized_asset not in self._normalize_text(pi["asset"]):
                continue
            items.append(pi)

        items.sort(key=lambda item: item["timestamp"], reverse=True)

        total = len(items)
        start_index = (page - 1) * page_size
        end_index = start_index + page_size
        paginated_items = items[start_index:end_index]

        total_pages = max(1, (total + page_size - 1) // page_size)
        empty_state = total == 0

        return {
            "items": paginated_items,
            "filters": {
                "period": period,
                "market": normalized_market or None,
                "asset": normalized_asset or None,
            },
            "pagination": {
                "page": page,
                "page_size": page_size,
                "total": total,
                "total_pages": total_pages,
            },
            "empty_state": empty_state,
            "updated_at": now.isoformat(),
        }

    @staticmethod
    def _normalize_result_token(value: Any) -> str:
        if isinstance(value, bool):
            return "positive" if value else "negative"
        if isinstance(value, (int, float)):
            if value > 0:
                return "positive"
            if value < 0:
                return "negative"
            return ""
        if not isinstance(value, str):
            return ""
        return value.strip().lower()

    def _extract_accuracy_outcome(self, recommendation: dict[str, Any]) -> str | None:
        direct_fields = (
            recommendation.get("result"),
            recommendation.get("outcome"),
            recommendation.get("status_result"),
            recommendation.get("performance"),
        )

        for raw_value in direct_fields:
            token = self._normalize_result_token(raw_value)
            if token in {"positive", "profit", "win", "won", "success"}:
                return "positive"
            if token in {"negative", "loss", "lose", "failed"}:
                return "negative"

        pnl_candidates = (
            recommendation.get("pnl"),
            recommendation.get("p_l"),
            recommendation.get("pnl_cents"),
        )
        for candidate in pnl_candidates:
            token = self._normalize_result_token(candidate)
            if token in {"positive", "negative"}:
                return token

        return None

    def _resolve_last_data_update_at(self, operations: list[dict[str, Any]]) -> datetime | None:
        timestamps = []
        for operation in operations:
            parsed = self._coerce_operation_timestamp(operation)
            if parsed:
                timestamps.append(parsed)

        if not timestamps:
            return None

        return max(timestamps)

    def get_accuracy_status(self, *, uid: str) -> dict[str, Any]:
        """Build accuracy status from audit_logs and flow_results (global platform data)."""
        now = self._now()

        # --- aggregate from flow_results (feedback / accuracy) ---
        total_hits = 0
        total_misses = 0
        total_results = 0

        for snapshot in self.db.collection("flow_results").stream():
            raw = snapshot.to_dict() if hasattr(snapshot, "to_dict") else {}
            if not isinstance(raw, dict):
                continue
            total_results += 1
            feedback = raw.get("feedback")
            if isinstance(feedback, dict):
                outcome = (feedback.get("outcome") or "").strip().lower()
                if outcome == "hit":
                    total_hits += 1
                elif outcome == "miss":
                    total_misses += 1

        # --- aggregate from audit_logs (call success rate) ---
        total_calls = 0
        success_calls = 0

        for snapshot in self.db.collection("audit_logs").stream():
            raw = snapshot.to_dict() if hasattr(snapshot, "to_dict") else {}
            if not isinstance(raw, dict):
                continue
            slug = (raw.get("agentSlug") or raw.get("agent_slug") or "").strip()
            if not slug:
                continue
            total_calls += 1
            status = (raw.get("status") or "success").strip().lower()
            if status != "error":
                success_calls += 1

        evaluated = total_hits + total_misses
        accuracy_available = total_calls > 0
        accuracy_rate_pct = (
            round((total_hits / evaluated) * 100, 2) if evaluated > 0 else None
        )
        success_rate_pct = (
            round((success_calls / total_calls) * 100, 2) if total_calls > 0 else None
        )

        # Stale detection based on operations
        operations = self._fetch_operations(uid=uid)
        last_data_update_at = self._resolve_last_data_update_at(operations)
        stale_threshold_hours = 24
        stale_data = False
        if last_data_update_at:
            age = now - last_data_update_at
            stale_data = age > timedelta(hours=stale_threshold_hours)

        return {
            "accuracy_available": accuracy_available,
            "accuracy_rate_pct": accuracy_rate_pct,
            "accuracy_sample_size": evaluated,
            "success_rate_pct": success_rate_pct,
            "total_calls": total_calls,
            "total_results": total_results,
            "accuracy_formula_hint": "acertos / (acertos + erros) * 100",
            "last_data_update_at": last_data_update_at.isoformat() if last_data_update_at else None,
            "stale_data": stale_data,
            "stale_threshold_hours": stale_threshold_hours,
            "fallback_message": None if accuracy_available else "Disponivel quando agentes estiverem operacionais",
            "updated_at": now.isoformat(),
        }
