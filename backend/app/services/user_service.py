from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

import structlog
from firebase_admin import firestore

from app.core.firebase import get_firebase_app

logger = structlog.get_logger("users")


@dataclass(slots=True)
class OnboardingStatus:
    terms_accepted: bool
    terms_accepted_at: str | None
    assessment_completed: bool

    def as_dict(self) -> dict:
        return {
            "terms_accepted": self.terms_accepted,
            "terms_accepted_at": self.terms_accepted_at,
            "assessment_completed": self.assessment_completed,
        }


class UserService:
    def __init__(self, db_client=None) -> None:
        self.db = db_client or firestore.client(app=get_firebase_app())

    def _user_doc(self, uid: str):
        return self.db.collection("users").document(uid)

    @staticmethod
    def _now_iso() -> str:
        return datetime.now(UTC).isoformat()

    def get_onboarding_status(self, uid: str) -> dict:
        snapshot = self._user_doc(uid).get()
        data = snapshot.to_dict() if getattr(snapshot, "exists", False) else {}

        status = OnboardingStatus(
            terms_accepted=bool(data.get("terms_accepted", False)),
            terms_accepted_at=data.get("terms_accepted_at"),
            assessment_completed=bool(data.get("assessment_completed", False)),
        )
        return status.as_dict()

    def record_terms_consent(
        self,
        *,
        uid: str,
        terms_version: str,
        lgpd_consent_version: str,
        consent_source: str,
        request_id: str,
    ) -> dict:
        doc_ref = self._user_doc(uid)
        snapshot = doc_ref.get()
        existing = snapshot.to_dict() if getattr(snapshot, "exists", False) else {}

        already_accepted = bool(existing.get("terms_accepted", False))
        accepted_at = existing.get("terms_accepted_at")
        lgpd_accepted_at = existing.get("lgpd_consent_at")
        now_iso = self._now_iso()

        payload = {
            "terms_accepted": True,
            "terms_version": terms_version,
            "lgpd_consent": True,
            "lgpd_consent_version": lgpd_consent_version,
            "consent_source": consent_source,
            "updated_at": now_iso,
            "updated_by_request_id": request_id,
        }

        if not already_accepted:
            payload["terms_accepted_at"] = now_iso
            payload["lgpd_consent_at"] = now_iso
            accepted_at = now_iso
            lgpd_accepted_at = now_iso

        doc_ref.set(payload, merge=True)

        self.db.collection("audit_logs").document().set(
            {
                "event_type": "user_terms_consent_recorded",
                "user_id": uid,
                "terms_version": terms_version,
                "lgpd_consent_version": lgpd_consent_version,
                "consent_source": consent_source,
                "request_id": request_id,
                "created_at": now_iso,
                "idempotent_retry": already_accepted,
            }
        )

        logger.info(
            "terms_consent_recorded",
            request_id=request_id,
            user_id=uid,
            terms_version=terms_version,
            idempotent_retry=already_accepted,
        )

        return {
            "terms_accepted": True,
            "terms_accepted_at": accepted_at,
            "assessment_completed": bool(existing.get("assessment_completed", False)),
            "lgpd_consent": True,
            "lgpd_consent_at": lgpd_accepted_at,
            "terms_version": terms_version,
            "lgpd_consent_version": lgpd_consent_version,
            "consent_source": consent_source,
        }
