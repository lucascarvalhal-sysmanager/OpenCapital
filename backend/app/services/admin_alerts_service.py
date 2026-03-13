from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from firebase_admin import firestore
from google.cloud.firestore_v1.base_query import FieldFilter

from app.core.firebase import get_firebase_app

VALID_METRIC_KEYS = {"churn", "engagement", "mrr_change", "subscribers_change"}

DEFAULT_THRESHOLDS: dict[str, dict[str, Any]] = {
    "churn": {"operator": "gt", "value": 5.0, "severity": "critical", "enabled": True},
    "engagement": {"operator": "lt", "value": 40.0, "severity": "warning", "enabled": True},
    "mrr_change": {"operator": "lt", "value": -10.0, "severity": "critical", "enabled": True},
    "subscribers_change": {"operator": "lt", "value": -15.0, "severity": "warning", "enabled": True},
}

THRESHOLD_MESSAGES: dict[str, str] = {
    "churn": "Churn acima de {threshold}% — investigar cancelamentos",
    "engagement": "Engajamento abaixo de {threshold}% — revisar ativacoes",
    "mrr_change": "MRR caiu mais de {threshold}% — verificar receita",
    "subscribers_change": "Assinantes caiu mais de {threshold}% — revisar retencao",
}


class AdminAlertsService:
    def __init__(self, db_client=None) -> None:
        self.db = db_client or firestore.client(app=get_firebase_app())

    # --- Alert Evaluation (Task 1) ---

    def evaluate_alerts(self, metrics: dict[str, Any]) -> list[dict[str, Any]]:
        """Evaluate metrics against thresholds and return active alerts."""
        thresholds = self.get_thresholds()
        alerts: list[dict[str, Any]] = []

        metric_values = {
            "churn": metrics.get("churn", {}).get("current", 0.0),
            "engagement": metrics.get("engagement", {}).get("current", 0.0),
            "mrr_change": metrics.get("mrr", {}).get("change_pct", 0.0),
            "subscribers_change": metrics.get("active_subscribers", {}).get("change_pct", 0.0),
        }

        for key, threshold in thresholds.items():
            if not threshold.get("enabled", True):
                continue

            current_value = metric_values.get(key)
            if current_value is None:
                continue

            operator = threshold["operator"]
            threshold_value = threshold["value"]
            triggered = False

            if operator == "gt" and current_value > threshold_value:
                triggered = True
            elif operator == "lt" and current_value < threshold_value:
                triggered = True

            if triggered:
                message_template = THRESHOLD_MESSAGES.get(key, "Metrica {key} fora do limite")
                message = message_template.format(threshold=abs(threshold_value), key=key)
                alerts.append({
                    "metric_key": key,
                    "severity": threshold["severity"],
                    "current_value": current_value,
                    "threshold_value": threshold_value,
                    "operator": operator,
                    "message": message,
                })

        return alerts

    # --- Alert Persistence (Task 2) ---

    def save_alert(self, alert: dict[str, Any]) -> str | None:
        """Persist a new alert if no duplicate exists for same metric in last 24h."""
        now = datetime.now(UTC)
        cutoff = now - timedelta(hours=24)

        existing = (
            self.db.collection("admin_alerts")
            .where(filter=FieldFilter("metric_key", "==", alert["metric_key"]))
            .where(filter=FieldFilter("status", "==", "active"))
            .where(filter=FieldFilter("triggered_at", ">=", cutoff.isoformat()))
            .stream()
        )

        for _ in existing:
            return None  # duplicate exists

        doc_ref = self.db.collection("admin_alerts").document()
        doc_data = {
            "metric_key": alert["metric_key"],
            "severity": alert["severity"],
            "current_value": alert["current_value"],
            "threshold_value": alert["threshold_value"],
            "operator": alert["operator"],
            "message": alert["message"],
            "triggered_at": now.isoformat(),
            "status": "active",
            "acknowledged_by": None,
            "acknowledged_at": None,
        }
        doc_ref.set(doc_data)
        return doc_ref.id

    def save_triggered_alerts(self, alerts: list[dict[str, Any]]) -> None:
        """Persist all triggered alerts (with deduplication)."""
        for alert in alerts:
            self.save_alert(alert)

    def list_alerts(
        self,
        page: int = 1,
        page_size: int = 20,
        status_filter: str = "all",
    ) -> dict[str, Any]:
        """List alert history with pagination."""
        query = self.db.collection("admin_alerts").order_by(
            "triggered_at", direction=firestore.Query.DESCENDING
        )

        if status_filter in ("active", "acknowledged"):
            query = query.where(filter=FieldFilter("status", "==", status_filter))

        all_docs = list(query.stream())
        total = len(all_docs)
        total_pages = max(1, (total + page_size - 1) // page_size)

        start = (page - 1) * page_size
        end = start + page_size
        page_docs = all_docs[start:end]

        alerts = []
        for doc in page_docs:
            data = doc.to_dict() or {}
            data["id"] = doc.id
            alerts.append(data)

        return {
            "alerts": alerts,
            "pagination": {
                "page": page,
                "page_size": page_size,
                "total": total,
                "total_pages": total_pages,
                "has_next": page < total_pages,
            },
        }

    def acknowledge_alert(self, alert_id: str, admin_uid: str) -> dict[str, Any] | None:
        """Mark an alert as acknowledged."""
        doc_ref = self.db.collection("admin_alerts").document(alert_id)
        doc = doc_ref.get()

        if not doc.exists:
            return None

        now = datetime.now(UTC)
        doc_ref.update({
            "status": "acknowledged",
            "acknowledged_by": admin_uid,
            "acknowledged_at": now.isoformat(),
        })

        data = doc.to_dict() or {}
        data["id"] = doc.id
        data["status"] = "acknowledged"
        data["acknowledged_by"] = admin_uid
        data["acknowledged_at"] = now.isoformat()
        return data

    def count_active_alerts(self) -> int:
        """Count currently active (unacknowledged) alerts."""
        docs = list(
            self.db.collection("admin_alerts")
            .where(filter=FieldFilter("status", "==", "active"))
            .stream()
        )
        return len(docs)

    # --- Threshold Configuration (Task 3) ---

    def get_thresholds(self) -> dict[str, dict[str, Any]]:
        """Return configured thresholds or defaults."""
        doc = self.db.collection("admin_alert_config").document("thresholds").get()
        if doc.exists:
            data = doc.to_dict() or {}
            if data:
                return data
        return dict(DEFAULT_THRESHOLDS)

    def update_thresholds(self, thresholds: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
        """Save custom threshold configuration."""
        # Validate metric keys
        filtered = {k: v for k, v in thresholds.items() if k in VALID_METRIC_KEYS}
        self.db.collection("admin_alert_config").document("thresholds").set(filtered)
        return filtered
