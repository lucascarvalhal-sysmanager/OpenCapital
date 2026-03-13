from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import structlog
from firebase_admin import firestore
from google.cloud.firestore_v1.base_query import FieldFilter

from app.core.firebase import get_firebase_app

logger = structlog.get_logger("data_export")


class DataExportService:
    def __init__(self, db_client=None) -> None:
        self.db = db_client or firestore.client(app=get_firebase_app())

    @staticmethod
    def _now_iso() -> str:
        return datetime.now(UTC).isoformat()

    @staticmethod
    def _serialize(value: Any) -> Any:
        if hasattr(value, "isoformat"):
            return value.isoformat()
        if hasattr(value, "timestamp"):
            return datetime.fromtimestamp(value.timestamp(), tz=UTC).isoformat()
        return value

    def _serialize_doc(self, data: dict) -> dict:
        return {k: self._serialize(v) for k, v in data.items()}

    def export_user_data(self, *, uid: str, request_id: str) -> dict:
        now_iso = self._now_iso()

        # Profile
        user_snap = self.db.collection("users").document(uid).get()
        profile = self._serialize_doc(user_snap.to_dict() or {}) if user_snap.exists else {}

        # Subscriptions
        subs = [
            self._serialize_doc(doc.to_dict() or {})
            for doc in self.db.collection("users").document(uid)
            .collection("subscriptions").stream()
        ]

        # Operations
        ops = [
            self._serialize_doc(doc.to_dict() or {})
            for doc in self.db.collection("operations")
            .where(filter=FieldFilter("userId", "==", uid)).stream()
        ]

        # Recommendations
        recs = [
            self._serialize_doc(doc.to_dict() or {})
            for doc in self.db.collection("recommendations")
            .where(filter=FieldFilter("userId", "==", uid)).stream()
        ]

        # Audit logs (user's own events only)
        logs = [
            self._serialize_doc(doc.to_dict() or {})
            for doc in self.db.collection("audit_logs")
            .where(filter=FieldFilter("user_id", "==", uid)).stream()
        ]

        # Record audit event
        self.db.collection("audit_logs").document().set({
            "event_type": "user_data_export_requested",
            "user_id": uid,
            "request_id": request_id,
            "created_at": now_iso,
        })

        logger.info("data_export_completed", user_id=uid, request_id=request_id)

        return {
            "exported_at": now_iso,
            "user_id": uid,
            "profile": profile,
            "subscriptions": subs,
            "operations": ops,
            "recommendations": recs,
            "audit_logs": logs,
        }
