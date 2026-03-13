from __future__ import annotations

import secrets
from datetime import UTC, datetime, timedelta

import structlog
from firebase_admin import auth, firestore

from app.core.config import Settings, get_settings
from app.core.exceptions import AppException
from app.core.firebase import get_firebase_app
from app.services.activecampaign_service import ActiveCampaignService

logger = structlog.get_logger("password_reset_service")

TOKEN_EXPIRY_HOURS = 1
COLLECTION = "password_reset_tokens"


class PasswordResetService:
    def __init__(
        self,
        *,
        settings: Settings | None = None,
        auth_client=None,
        db_client=None,
        ac_service: ActiveCampaignService | None = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._auth = auth_client or auth
        self._db = db_client or firestore.client(app=get_firebase_app())
        self._ac = ac_service or ActiveCampaignService(settings=self._settings)

    def request_reset(self, email: str) -> None:
        """Request a password reset. Never reveals whether the email exists."""
        user_not_found = getattr(self._auth, "UserNotFoundError", Exception)
        try:
            user = self._auth.get_user_by_email(email)
        except user_not_found:
            logger.info("password_reset_requested_unknown_email", email=email)
            return
        except Exception:
            logger.error("password_reset_lookup_failed", email=email, exc_info=True)
            return

        token = secrets.token_urlsafe(32)
        now = datetime.now(UTC)
        expires_at = now + timedelta(hours=TOKEN_EXPIRY_HOURS)

        self._db.collection(COLLECTION).document(token).set({
            "email": email,
            "user_uid": user.uid,
            "status": "pending",
            "created_at": now.isoformat(),
            "expires_at": expires_at.isoformat(),
            "used_at": None,
        })

        reset_link = f"{self._settings.frontend_url}/reset-password?token={token}"

        try:
            self._ac.send_password_reset_email(
                email=email,
                reset_link=reset_link,
                user_name=getattr(user, "display_name", None),
            )
            logger.info("password_reset_email_sent", email=email)
        except Exception:
            logger.error("password_reset_email_failed", email=email, exc_info=True)
            raise AppException(
                code="EMAIL_SEND_FAILED",
                detail="Falha ao enviar email de reset. Tente novamente.",
                status_code=500,
            ) from None

    def validate_token(self, token: str) -> dict:
        """Validate a reset token. Returns {valid, reason?}."""
        doc = self._db.collection(COLLECTION).document(token).get()
        if not doc.exists:
            return {"valid": False, "reason": "not_found"}

        data = doc.to_dict()
        if data.get("status") == "used":
            return {"valid": False, "reason": "used"}

        expires_at = datetime.fromisoformat(data["expires_at"])
        if datetime.now(UTC) > expires_at:
            return {"valid": False, "reason": "expired"}

        return {"valid": True}

    def reset_password(self, token: str, new_password: str) -> None:
        """Reset password using a valid token."""
        doc_ref = self._db.collection(COLLECTION).document(token)
        doc = doc_ref.get()

        if not doc.exists:
            raise AppException(
                code="INVALID_TOKEN",
                detail="Token de reset invalido.",
                status_code=400,
            )

        data = doc.to_dict()

        if data.get("status") == "used":
            raise AppException(
                code="TOKEN_ALREADY_USED",
                detail="Este link de reset ja foi utilizado.",
                status_code=400,
            )

        expires_at = datetime.fromisoformat(data["expires_at"])
        if datetime.now(UTC) > expires_at:
            raise AppException(
                code="TOKEN_EXPIRED",
                detail="Este link de reset expirou. Solicite um novo.",
                status_code=400,
            )

        uid = data["user_uid"]
        self._auth.update_user(uid, password=new_password)

        doc_ref.update({
            "status": "used",
            "used_at": datetime.now(UTC).isoformat(),
        })

        logger.info(
            "password_reset_completed",
            user_uid=uid,
            email=data.get("email"),
        )
