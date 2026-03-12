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

    def revoke_lgpd_consent(self, *, uid: str, request_id: str) -> dict:
        doc_ref = self._user_doc(uid)
        now_iso = self._now_iso()

        doc_ref.set(
            {
                "lgpd_consent": False,
                "lgpd_consent_revoked_at": now_iso,
                "updated_at": now_iso,
                "updated_by_request_id": request_id,
            },
            merge=True,
        )

        self.db.collection("audit_logs").document().set(
            {
                "event_type": "user_lgpd_consent_revoked",
                "user_id": uid,
                "request_id": request_id,
                "created_at": now_iso,
            }
        )

        logger.info(
            "lgpd_consent_revoked",
            user_id=uid,
            request_id=request_id,
        )

        return {
            "lgpd_consent": False,
            "lgpd_consent_revoked_at": now_iso,
        }

    def get_profile(self, uid: str) -> dict:
        snapshot = self._user_doc(uid).get()
        data = snapshot.to_dict() if getattr(snapshot, "exists", False) else {}
        return {
            "user_name": data.get("user_name"),
            "investment_profile": data.get("investment_profile"),
            "investment_mode": data.get("investment_mode"),
            "experience_years": data.get("experience_years"),
            "risk_tolerance_level": data.get("risk_tolerance_level"),
            "market_knowledge": data.get("market_knowledge"),
            "trader_level": data.get("trader_level"),
            "assessment_completed": bool(data.get("assessment_completed", False)),
            "assessment_completed_at": data.get("assessment_completed_at"),
            "education_profile_level": data.get("education_profile_level"),
            "mission_profile_level": data.get("mission_profile_level"),
            "lgpd_consent": data.get("lgpd_consent"),
            "lgpd_consent_at": data.get("lgpd_consent_at"),
            "lgpd_consent_version": data.get("lgpd_consent_version"),
            "lgpd_consent_revoked_at": data.get("lgpd_consent_revoked_at"),
        }

    @staticmethod
    def _compute_trader_level(
        *,
        experience_years: str,
        market_knowledge: str,
        risk_tolerance_level: str,
        investment_profile: str,
    ) -> str:
        score_map = {
            "0_1": 0,
            "2_5": 1,
            "6_plus": 2,
            "basico": 0,
            "intermediario": 1,
            "avancado": 2,
            "baixo": 0,
            "medio": 1,
            "alto": 2,
            "preservacao": 0,
            "equilibrado": 1,
            "crescimento": 2,
        }
        score = (
            score_map[experience_years]
            + score_map[market_knowledge]
            + score_map[risk_tolerance_level]
            + score_map[investment_profile]
        )
        if score <= 3:
            return "iniciante"
        if score <= 6:
            return "intermediario"
        return "avancado"

    def record_assessment(
        self,
        *,
        uid: str,
        user_name: str,
        investment_profile: str,
        investment_mode: str,
        experience_years: str,
        risk_tolerance_level: str,
        market_knowledge: str,
        assessment_version: str,
        assessment_source: str,
        request_id: str,
    ) -> dict:
        doc_ref = self._user_doc(uid)
        snapshot = doc_ref.get()
        existing = snapshot.to_dict() if getattr(snapshot, "exists", False) else {}

        already_completed = bool(existing.get("assessment_completed", False))
        completed_at = existing.get("assessment_completed_at")
        now_iso = self._now_iso()

        trader_level = self._compute_trader_level(
            experience_years=experience_years,
            market_knowledge=market_knowledge,
            risk_tolerance_level=risk_tolerance_level,
            investment_profile=investment_profile,
        )
        if not completed_at:
            completed_at = now_iso

        payload = {
            "user_name": user_name,
            "investment_profile": investment_profile,
            "investment_mode": investment_mode,
            "experience_years": experience_years,
            "risk_tolerance_level": risk_tolerance_level,
            "market_knowledge": market_knowledge,
            "trader_level": trader_level,
            "assessment_completed": True,
            "assessment_completed_at": completed_at,
            "assessment_version": assessment_version,
            "assessment_source": assessment_source,
            "assessment_answers": {
                "user_name": user_name,
                "investment_profile": investment_profile,
                "investment_mode": investment_mode,
                "experience_years": experience_years,
                "risk_tolerance_level": risk_tolerance_level,
                "market_knowledge": market_knowledge,
            },
            "education_profile_level": trader_level,
            "mission_profile_level": trader_level,
            "updated_at": now_iso,
            "updated_by_request_id": request_id,
        }
        doc_ref.set(payload, merge=True)

        self.db.collection("audit_logs").document().set(
            {
                "event_type": "user_assessment_recorded",
                "user_id": uid,
                "trader_level": trader_level,
                "assessment_version": assessment_version,
                "assessment_source": assessment_source,
                "request_id": request_id,
                "created_at": now_iso,
                "idempotent_retry": already_completed,
            }
        )

        logger.info(
            "assessment_recorded",
            request_id=request_id,
            user_id=uid,
            trader_level=trader_level,
            idempotent_retry=already_completed,
        )

        return {
            "trader_level": trader_level,
            "assessment_completed": True,
            "assessment_completed_at": completed_at,
            "education_profile_level": trader_level,
            "mission_profile_level": trader_level,
            "assessment_version": assessment_version,
            "assessment_source": assessment_source,
        }
