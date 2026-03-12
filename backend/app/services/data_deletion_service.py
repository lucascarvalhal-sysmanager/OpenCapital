from __future__ import annotations

from datetime import UTC, datetime, timedelta

import structlog
from firebase_admin import auth, firestore

from app.core.firebase import get_firebase_app

logger = structlog.get_logger("data_deletion")

RETENTION_DAYS = 30


class DataDeletionService:
    def __init__(self, db_client=None, auth_client=None) -> None:
        get_firebase_app()
        self.db = db_client or firestore.client(app=get_firebase_app())
        self.auth_client = auth_client or auth

    @staticmethod
    def _now_iso() -> str:
        return datetime.now(UTC).isoformat()

    def request_deletion(self, *, uid: str, request_id: str) -> dict:
        now = datetime.now(UTC)
        now_iso = now.isoformat()
        scheduled_at = (now + timedelta(days=RETENTION_DAYS)).isoformat()

        user_ref = self.db.collection("users").document(uid)

        # Mark user for deletion
        user_ref.set(
            {
                "deletion_requested": True,
                "deletion_requested_at": now_iso,
                "deletion_scheduled_at": scheduled_at,
                "is_active": False,
                "subscription_status": "cancelled",
                "updated_at": now_iso,
                "updated_by_request_id": request_id,
            },
            merge=True,
        )

        # Disable Firebase Auth account
        self.auth_client.update_user(uid, disabled=True)

        # Update custom claims to block login
        auth_user = self.auth_client.get_user(uid)
        claims = dict(getattr(auth_user, "custom_claims", {}) or {})
        claims["subscription"] = "cancelled"
        self.auth_client.set_custom_user_claims(uid, claims)

        # Audit log (append-only, never deleted)
        self.db.collection("audit_logs").document().set({
            "event_type": "user_data_deletion_requested",
            "user_id": uid,
            "retention_days": RETENTION_DAYS,
            "deletion_scheduled_at": scheduled_at,
            "request_id": request_id,
            "created_at": now_iso,
        })

        logger.info(
            "data_deletion_requested",
            user_id=uid,
            request_id=request_id,
            scheduled_at=scheduled_at,
        )

        return {
            "deletion_requested": True,
            "deletion_requested_at": now_iso,
            "deletion_scheduled_at": scheduled_at,
            "retention_days": RETENTION_DAYS,
        }
