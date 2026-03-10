from __future__ import annotations

from datetime import UTC, datetime, timedelta
from unittest.mock import MagicMock

import pytest

from app.services.admin_metrics_service import AdminMetricsService, SUBSCRIPTION_PRICE


def _make_user(
    *,
    uid: str = "user-1",
    subscription_status: str = "active",
    created_at: datetime | None = None,
) -> dict:
    data = {
        "_id": uid,
        "subscription_status": subscription_status,
        "email": f"{uid}@test.com",
    }
    if created_at:
        ts = MagicMock()
        ts.timestamp.return_value = created_at.timestamp()
        data["created_at"] = ts
    return data


def _make_xp_event(*, user_id: str, created_at: datetime) -> dict:
    ts = MagicMock()
    ts.timestamp.return_value = created_at.timestamp()
    ts.date.return_value = created_at.date()
    return {"_user_id": user_id, "created_at": ts}


def _create_mock_db(users: list[dict], xp_events: list[dict] | None = None) -> MagicMock:
    db = MagicMock()

    # Mock users collection
    user_docs = []
    for u in users:
        doc = MagicMock()
        doc.id = u["_id"]
        doc.to_dict.return_value = {k: v for k, v in u.items() if k != "_id"}
        user_docs.append(doc)

    users_collection = MagicMock()
    users_collection.stream.return_value = iter(user_docs)

    # Mock xp_events subcollection
    xp_events = xp_events or []
    xp_by_user: dict[str, list] = {}
    for e in xp_events:
        uid = e["_user_id"]
        xp_by_user.setdefault(uid, []).append(e)

    def collection_handler(name: str):
        if name == "users":
            mock_col = MagicMock()
            mock_col.stream.return_value = iter(user_docs)

            def document_handler(user_id: str):
                mock_doc = MagicMock()

                def subcollection_handler(sub_name: str):
                    if sub_name == "xp_events":
                        mock_sub = MagicMock()

                        def where_handler(*args, **kwargs):
                            mock_query = MagicMock()
                            user_events = xp_by_user.get(user_id, [])
                            event_docs = []
                            for ev in user_events:
                                edoc = MagicMock()
                                edoc.to_dict.return_value = ev
                                event_docs.append(edoc)
                            mock_query.stream.return_value = iter(event_docs)
                            return mock_query

                        mock_sub.where = where_handler
                        return mock_sub
                    return MagicMock()

                mock_doc.collection = subcollection_handler
                return mock_doc

            mock_col.document = document_handler
            return mock_col
        return MagicMock()

    db.collection = collection_handler
    return db


class TestAdminMetricsService:
    def test_empty_database_returns_zero_metrics(self) -> None:
        db = _create_mock_db(users=[])
        service = AdminMetricsService(db_client=db)
        result = service.get_metrics(period="30d")

        assert result["mrr"]["current"] == 0
        assert result["churn"]["current"] == 0
        assert result["active_subscribers"]["current"] == 0
        assert result["dau"]["current"] == 0
        assert result["mau"]["current"] == 0
        assert result["engagement"]["current"] == 0
        assert result["period"] == "30d"

    def test_active_subscribers_counted(self) -> None:
        users = [
            _make_user(uid="u1", subscription_status="active"),
            _make_user(uid="u2", subscription_status="active"),
            _make_user(uid="u3", subscription_status="cancelled"),
        ]
        db = _create_mock_db(users=users)
        service = AdminMetricsService(db_client=db)
        result = service.get_metrics(period="30d")

        assert result["active_subscribers"]["current"] == 2
        assert result["mrr"]["current"] == 2 * SUBSCRIPTION_PRICE / 100

    def test_dau_counts_unique_users(self) -> None:
        now = datetime.now(UTC)
        users = [
            _make_user(uid="u1", subscription_status="active"),
            _make_user(uid="u2", subscription_status="active"),
        ]
        xp_events = [
            _make_xp_event(user_id="u1", created_at=now),
            _make_xp_event(user_id="u1", created_at=now),  # duplicate
            _make_xp_event(user_id="u2", created_at=now),
        ]
        db = _create_mock_db(users=users, xp_events=xp_events)
        service = AdminMetricsService(db_client=db)
        result = service.get_metrics(period="30d")

        assert result["dau"]["current"] == 2

    def test_period_parameter_passes_through(self) -> None:
        db = _create_mock_db(users=[])
        service = AdminMetricsService(db_client=db)

        for p in ["7d", "30d", "90d", "ytd"]:
            result = service.get_metrics(period=p)
            assert result["period"] == p

    def test_change_pct_calculated(self) -> None:
        result = AdminMetricsService._build_metric(current=10, previous=8, series=[])
        assert result["change_pct"] == 25.0

    def test_change_pct_from_zero(self) -> None:
        result = AdminMetricsService._build_metric(current=5, previous=0, series=[])
        assert result["change_pct"] == 100.0

    def test_change_pct_both_zero(self) -> None:
        result = AdminMetricsService._build_metric(current=0, previous=0, series=[])
        assert result["change_pct"] == 0.0

    def test_series_has_date_and_value(self) -> None:
        users = [_make_user(uid="u1", subscription_status="active")]
        db = _create_mock_db(users=users)
        service = AdminMetricsService(db_client=db)
        result = service.get_metrics(period="7d")

        series = result["mrr"]["series"]
        assert len(series) > 0
        assert "date" in series[0]
        assert "value" in series[0]
