from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from firebase_admin import firestore
from google.cloud.firestore_v1.base_query import FieldFilter

from app.core.firebase import get_firebase_app

SUBSCRIPTION_PRICE = 299_00  # R$299 in cents


class AdminMetricsService:
    def __init__(self, db_client=None) -> None:
        self.db = db_client or firestore.client(app=get_firebase_app())

    def get_metrics(self, period: str = "30d") -> dict[str, Any]:
        now = datetime.now(UTC)
        current_start, previous_start, previous_end = self._resolve_period(now, period)

        users = self._load_all_users()
        xp_events = self._load_xp_events(previous_start)

        current_active = [u for u in users if self._is_active_at(u, now)]
        previous_active = [u for u in users if self._is_active_at(u, previous_end)]

        # Churn: users active at start of current period that are no longer active
        active_at_period_start = [u for u in users if self._is_active_at(u, current_start)]
        churned = [u for u in active_at_period_start if not self._is_active_at(u, now)]
        churn_current = (len(churned) / len(active_at_period_start) * 100) if active_at_period_start else 0.0

        active_at_prev_start = [u for u in users if self._is_active_at(u, previous_start)]
        churned_prev = [u for u in active_at_prev_start if not self._is_active_at(u, previous_end)]
        churn_previous = (len(churned_prev) / len(active_at_prev_start) * 100) if active_at_prev_start else 0.0

        # DAU/MAU
        today = now.date()
        dau_current = self._count_unique_users_on_date(xp_events, today)
        yesterday = today - timedelta(days=1)
        dau_previous = self._count_unique_users_on_date(xp_events, yesterday)

        mau_current = self._count_unique_users_in_range(xp_events, now - timedelta(days=30), now)
        mau_previous = self._count_unique_users_in_range(
            xp_events, now - timedelta(days=60), now - timedelta(days=30)
        )

        engagement_current = (dau_current / mau_current * 100) if mau_current else 0.0
        engagement_previous = (dau_previous / mau_previous * 100) if mau_previous else 0.0

        # Time series
        days = self._get_series_dates(current_start, now)

        return {
            "mrr": self._build_metric(
                current=len(current_active) * SUBSCRIPTION_PRICE / 100,
                previous=len(previous_active) * SUBSCRIPTION_PRICE / 100,
                series=self._subscribers_series(users, days),
            ),
            "churn": self._build_metric(
                current=round(churn_current, 2),
                previous=round(churn_previous, 2),
                series=self._churn_series(users, days),
            ),
            "active_subscribers": self._build_metric(
                current=len(current_active),
                previous=len(previous_active),
                series=self._subscribers_series(users, days),
            ),
            "dau": self._build_metric(
                current=dau_current,
                previous=dau_previous,
                series=self._dau_series(xp_events, days),
            ),
            "mau": self._build_metric(
                current=mau_current,
                previous=mau_previous,
                series=self._mau_series(xp_events, days),
            ),
            "engagement": self._build_metric(
                current=round(engagement_current, 2),
                previous=round(engagement_previous, 2),
                series=self._engagement_series(xp_events, days),
            ),
            "period": period,
        }

    # --- Data Loading ---

    def _load_all_users(self) -> list[dict[str, Any]]:
        users: list[dict[str, Any]] = []
        for doc in self.db.collection("users").stream():
            data = doc.to_dict() or {}
            data["_id"] = doc.id
            users.append(data)
        return users

    def _load_xp_events(self, since: datetime) -> list[dict[str, Any]]:
        """Load xp_events from all users since a given date."""
        events: list[dict[str, Any]] = []
        for user_doc in self.db.collection("users").stream():
            user_id = user_doc.id
            xp_ref = (
                self.db.collection("users")
                .document(user_id)
                .collection("xp_events")
                .where(filter=FieldFilter("created_at", ">=", since))
            )
            for event_doc in xp_ref.stream():
                event_data = event_doc.to_dict() or {}
                event_data["_user_id"] = user_id
                events.append(event_data)
        return events

    # --- Helpers ---

    @staticmethod
    def _is_active_at(user: dict[str, Any], at: datetime) -> bool:
        status = user.get("subscription_status")
        if status != "active":
            return False
        created = user.get("created_at")
        if created and hasattr(created, "timestamp"):
            return created.timestamp() <= at.timestamp()
        return True

    @staticmethod
    def _resolve_period(now: datetime, period: str) -> tuple[datetime, datetime, datetime]:
        if period == "7d":
            delta = timedelta(days=7)
        elif period == "90d":
            delta = timedelta(days=90)
        elif period == "ytd":
            delta = now - datetime(now.year, 1, 1, tzinfo=UTC)
        else:
            delta = timedelta(days=30)

        current_start = now - delta
        previous_end = current_start
        previous_start = previous_end - delta
        return current_start, previous_start, previous_end

    @staticmethod
    def _get_series_dates(start: datetime, end: datetime) -> list[datetime]:
        dates: list[datetime] = []
        current = start.replace(hour=0, minute=0, second=0, microsecond=0)
        end_date = end.replace(hour=0, minute=0, second=0, microsecond=0)
        while current <= end_date:
            dates.append(current)
            current += timedelta(days=1)
        return dates

    @staticmethod
    def _build_metric(
        current: float, previous: float, series: list[dict[str, Any]]
    ) -> dict[str, Any]:
        if previous != 0:
            change_pct = round((current - previous) / previous * 100, 2)
        elif current != 0:
            change_pct = 100.0
        else:
            change_pct = 0.0
        return {
            "current": current,
            "previous": previous,
            "change_pct": change_pct,
            "series": series,
        }

    @staticmethod
    def _count_unique_users_on_date(events: list[dict[str, Any]], target_date) -> int:
        unique: set[str] = set()
        for e in events:
            created = e.get("created_at")
            if created and hasattr(created, "date"):
                if created.date() == target_date:
                    unique.add(e.get("_user_id", ""))
            elif created and hasattr(created, "timestamp"):
                event_date = datetime.fromtimestamp(created.timestamp(), tz=UTC).date()
                if event_date == target_date:
                    unique.add(e.get("_user_id", ""))
        return len(unique)

    @staticmethod
    def _count_unique_users_in_range(
        events: list[dict[str, Any]], start: datetime, end: datetime
    ) -> int:
        unique: set[str] = set()
        for e in events:
            created = e.get("created_at")
            if not created:
                continue
            if hasattr(created, "timestamp"):
                ts = created.timestamp()
                if start.timestamp() <= ts <= end.timestamp():
                    unique.add(e.get("_user_id", ""))
        return len(unique)

    # --- Time Series Builders ---

    def _subscribers_series(
        self, users: list[dict[str, Any]], dates: list[datetime]
    ) -> list[dict[str, Any]]:
        series: list[dict[str, Any]] = []
        for d in dates:
            count = sum(1 for u in users if self._is_active_at(u, d))
            series.append({"date": d.strftime("%Y-%m-%d"), "value": count * SUBSCRIPTION_PRICE / 100})
        return series

    def _churn_series(
        self, users: list[dict[str, Any]], dates: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        # Simplified: return empty series for churn (hard to compute daily)
        return [{"date": d.strftime("%Y-%m-%d"), "value": 0.0} for d in dates]

    def _dau_series(
        self, events: list[dict[str, Any]], dates: list[datetime]
    ) -> list[dict[str, Any]]:
        series: list[dict[str, Any]] = []
        for d in dates:
            count = self._count_unique_users_on_date(events, d.date())
            series.append({"date": d.strftime("%Y-%m-%d"), "value": count})
        return series

    def _mau_series(
        self, events: list[dict[str, Any]], dates: list[datetime]
    ) -> list[dict[str, Any]]:
        series: list[dict[str, Any]] = []
        for d in dates:
            count = self._count_unique_users_in_range(events, d - timedelta(days=30), d)
            series.append({"date": d.strftime("%Y-%m-%d"), "value": count})
        return series

    def _engagement_series(
        self, events: list[dict[str, Any]], dates: list[datetime]
    ) -> list[dict[str, Any]]:
        series: list[dict[str, Any]] = []
        for d in dates:
            dau = self._count_unique_users_on_date(events, d.date())
            mau = self._count_unique_users_in_range(events, d - timedelta(days=30), d)
            engagement = round(dau / mau * 100, 2) if mau else 0.0
            series.append({"date": d.strftime("%Y-%m-%d"), "value": engagement})
        return series
