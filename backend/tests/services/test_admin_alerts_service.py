from __future__ import annotations

from datetime import UTC, datetime, timedelta
from unittest.mock import MagicMock

import pytest

from app.services.admin_alerts_service import AdminAlertsService, DEFAULT_THRESHOLDS


def _create_mock_db(
    thresholds_doc: dict | None = None,
    alerts: list[dict] | None = None,
) -> MagicMock:
    db = MagicMock()

    # Mock admin_alert_config collection
    config_doc = MagicMock()
    if thresholds_doc is not None:
        config_doc.exists = True
        config_doc.to_dict.return_value = thresholds_doc
    else:
        config_doc.exists = False
        config_doc.to_dict.return_value = {}

    config_col = MagicMock()
    config_col.document.return_value = MagicMock(get=MagicMock(return_value=config_doc), set=MagicMock())

    # Mock admin_alerts collection
    alert_docs = []
    for a in (alerts or []):
        doc = MagicMock()
        doc.id = a.get("id", "alert-1")
        doc.exists = True
        doc.to_dict.return_value = {k: v for k, v in a.items() if k != "id"}
        alert_docs.append(doc)

    alerts_col = MagicMock()
    alerts_col.order_by.return_value = alerts_col
    alerts_col.where.return_value = alerts_col
    alerts_col.stream.return_value = iter(alert_docs)

    new_doc_ref = MagicMock()
    new_doc_ref.id = "new-alert-id"
    alerts_col.document.return_value = new_doc_ref

    def collection_handler(name: str):
        if name == "admin_alert_config":
            return config_col
        if name == "admin_alerts":
            return alerts_col
        return MagicMock()

    db.collection = collection_handler
    return db


def _make_metrics(
    churn: float = 3.0,
    engagement: float = 55.0,
    mrr_change: float = 5.0,
    subs_change: float = 2.0,
) -> dict:
    return {
        "churn": {"current": churn, "previous": 0, "change_pct": 0, "series": []},
        "engagement": {"current": engagement, "previous": 0, "change_pct": 0, "series": []},
        "mrr": {"current": 1000, "previous": 900, "change_pct": mrr_change, "series": []},
        "active_subscribers": {"current": 10, "previous": 9, "change_pct": subs_change, "series": []},
        "dau": {"current": 5, "previous": 4, "change_pct": 25.0, "series": []},
        "mau": {"current": 8, "previous": 7, "change_pct": 14.0, "series": []},
        "period": "30d",
    }


class TestEvaluateAlerts:
    def test_no_alerts_when_within_thresholds(self) -> None:
        db = _create_mock_db()
        service = AdminAlertsService(db_client=db)
        metrics = _make_metrics(churn=3.0, engagement=55.0, mrr_change=5.0, subs_change=2.0)
        alerts = service.evaluate_alerts(metrics)
        assert alerts == []

    def test_churn_critical_alert(self) -> None:
        db = _create_mock_db()
        service = AdminAlertsService(db_client=db)
        metrics = _make_metrics(churn=6.5)
        alerts = service.evaluate_alerts(metrics)
        assert len(alerts) == 1
        assert alerts[0]["metric_key"] == "churn"
        assert alerts[0]["severity"] == "critical"
        assert alerts[0]["current_value"] == 6.5
        assert alerts[0]["operator"] == "gt"

    def test_engagement_warning_alert(self) -> None:
        db = _create_mock_db()
        service = AdminAlertsService(db_client=db)
        metrics = _make_metrics(engagement=35.0)
        alerts = service.evaluate_alerts(metrics)
        assert len(alerts) == 1
        assert alerts[0]["metric_key"] == "engagement"
        assert alerts[0]["severity"] == "warning"

    def test_mrr_change_critical_alert(self) -> None:
        db = _create_mock_db()
        service = AdminAlertsService(db_client=db)
        metrics = _make_metrics(mrr_change=-15.0)
        alerts = service.evaluate_alerts(metrics)
        assert len(alerts) == 1
        assert alerts[0]["metric_key"] == "mrr_change"
        assert alerts[0]["severity"] == "critical"

    def test_subscribers_change_warning_alert(self) -> None:
        db = _create_mock_db()
        service = AdminAlertsService(db_client=db)
        metrics = _make_metrics(subs_change=-20.0)
        alerts = service.evaluate_alerts(metrics)
        assert len(alerts) == 1
        assert alerts[0]["metric_key"] == "subscribers_change"
        assert alerts[0]["severity"] == "warning"

    def test_multiple_alerts(self) -> None:
        db = _create_mock_db()
        service = AdminAlertsService(db_client=db)
        metrics = _make_metrics(churn=7.0, engagement=30.0)
        alerts = service.evaluate_alerts(metrics)
        assert len(alerts) == 2
        keys = {a["metric_key"] for a in alerts}
        assert keys == {"churn", "engagement"}

    def test_disabled_threshold_skipped(self) -> None:
        custom = dict(DEFAULT_THRESHOLDS)
        custom["churn"] = {"operator": "gt", "value": 5.0, "severity": "critical", "enabled": False}
        db = _create_mock_db(thresholds_doc=custom)
        service = AdminAlertsService(db_client=db)
        metrics = _make_metrics(churn=7.0)
        alerts = service.evaluate_alerts(metrics)
        assert all(a["metric_key"] != "churn" for a in alerts)

    def test_custom_thresholds_used(self) -> None:
        custom = dict(DEFAULT_THRESHOLDS)
        custom["churn"] = {"operator": "gt", "value": 10.0, "severity": "critical", "enabled": True}
        db = _create_mock_db(thresholds_doc=custom)
        service = AdminAlertsService(db_client=db)
        # 7% churn: below custom 10% threshold
        metrics = _make_metrics(churn=7.0)
        alerts = service.evaluate_alerts(metrics)
        assert all(a["metric_key"] != "churn" for a in alerts)


class TestSaveAlert:
    def test_saves_when_no_duplicate(self) -> None:
        db = _create_mock_db(alerts=[])  # no existing alerts
        service = AdminAlertsService(db_client=db)
        result = service.save_alert({
            "metric_key": "churn",
            "severity": "critical",
            "current_value": 6.5,
            "threshold_value": 5.0,
            "operator": "gt",
            "message": "Churn alto",
        })
        assert result == "new-alert-id"

    def test_skips_duplicate(self) -> None:
        existing = [{"id": "old-1", "metric_key": "churn", "status": "active"}]
        db = _create_mock_db(alerts=existing)
        service = AdminAlertsService(db_client=db)
        result = service.save_alert({
            "metric_key": "churn",
            "severity": "critical",
            "current_value": 6.5,
            "threshold_value": 5.0,
            "operator": "gt",
            "message": "Churn alto",
        })
        assert result is None


class TestAcknowledgeAlert:
    def test_acknowledges_existing_alert(self) -> None:
        db = MagicMock()
        doc_mock = MagicMock()
        doc_mock.exists = True
        doc_mock.id = "alert-123"
        doc_mock.to_dict.return_value = {
            "metric_key": "churn",
            "severity": "critical",
            "status": "active",
        }
        doc_ref = MagicMock()
        doc_ref.get.return_value = doc_mock

        alerts_col = MagicMock()
        alerts_col.document.return_value = doc_ref
        db.collection = lambda name: alerts_col if name == "admin_alerts" else MagicMock()

        service = AdminAlertsService(db_client=db)
        result = service.acknowledge_alert("alert-123", "admin-uid")
        assert result is not None
        assert result["status"] == "acknowledged"
        assert result["acknowledged_by"] == "admin-uid"

    def test_returns_none_for_nonexistent_alert(self) -> None:
        db = MagicMock()
        doc_mock = MagicMock()
        doc_mock.exists = False
        doc_ref = MagicMock()
        doc_ref.get.return_value = doc_mock

        alerts_col = MagicMock()
        alerts_col.document.return_value = doc_ref
        db.collection = lambda name: alerts_col if name == "admin_alerts" else MagicMock()

        service = AdminAlertsService(db_client=db)
        result = service.acknowledge_alert("nonexistent", "admin-uid")
        assert result is None


class TestThresholdConfig:
    def test_returns_defaults_when_no_config(self) -> None:
        db = _create_mock_db(thresholds_doc=None)
        service = AdminAlertsService(db_client=db)
        thresholds = service.get_thresholds()
        assert thresholds == DEFAULT_THRESHOLDS

    def test_returns_custom_config(self) -> None:
        custom = {"churn": {"operator": "gt", "value": 10.0, "severity": "critical", "enabled": True}}
        db = _create_mock_db(thresholds_doc=custom)
        service = AdminAlertsService(db_client=db)
        thresholds = service.get_thresholds()
        assert thresholds["churn"]["value"] == 10.0

    def test_update_filters_invalid_keys(self) -> None:
        db = _create_mock_db()
        service = AdminAlertsService(db_client=db)
        result = service.update_thresholds({
            "churn": {"operator": "gt", "value": 8.0, "severity": "critical", "enabled": True},
            "invalid_key": {"operator": "gt", "value": 1.0, "severity": "warning", "enabled": True},
        })
        assert "churn" in result
        assert "invalid_key" not in result
