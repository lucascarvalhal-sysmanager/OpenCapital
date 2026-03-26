from __future__ import annotations

import secrets
from datetime import UTC, datetime, timedelta

import structlog
from google.cloud.firestore_v1 import FieldFilter

from app.core.config import Settings, get_settings
from app.core.exceptions import AppException
from app.core.firebase import get_firebase_app

logger = structlog.get_logger("verification_code_service")

MAX_ATTEMPTS = 3
CODE_TTL_MINUTES = 10
MAX_CODES_PER_HOUR = 5
COLLECTION = "login_verification_codes"


class VerificationCodeService:
    def __init__(
        self,
        *,
        settings: Settings | None = None,
        db_client=None,
        sendgrid_service=None,
    ) -> None:
        from firebase_admin import firestore

        from app.services.sendgrid_service import SendGridService

        self._settings = settings or get_settings()
        if not db_client:
            get_firebase_app()
        self._db = db_client or firestore.client()
        self._sendgrid = sendgrid_service or SendGridService(settings=self._settings)

    def generate_code(self) -> str:
        return f"{secrets.randbelow(100000):05d}"

    def create_and_send_code(
        self,
        user_id: str,
        email: str,
        method: str = "email",
        phone: str | None = None,
    ) -> str:
        self._check_rate_limit(email)
        self._invalidate_pending_codes(user_id)
        code = self.generate_code()
        now = datetime.now(UTC)
        expires_at = now + timedelta(minutes=CODE_TTL_MINUTES)
        doc_ref = self._db.collection(COLLECTION).document()
        doc_ref.set({
            "userId": user_id,
            "email": email,
            "code": code,
            "method": method,
            "status": "pending",
            "attempts": 0,
            "maxAttempts": MAX_ATTEMPTS,
            "createdAt": now.isoformat(),
            "expiresAt": expires_at.isoformat(),
        })
        if method == "whatsapp" and phone:
            self._sendgrid.send_login_code_whatsapp(phone=phone, code=code)
        else:
            self._sendgrid.send_login_code_email(email=email, code=code)
        logger.info(
            "verification_code_created",
            user_id=user_id,
            email=email,
            method=method,
            code_id=doc_ref.id,
            code=code,
        )
        return doc_ref.id

    def verify_code(self, code_id: str, code: str) -> dict:
        doc_ref = self._db.collection(COLLECTION).document(code_id)
        doc = doc_ref.get()
        if not doc.exists:
            raise AppException(
                code="CODE_NOT_FOUND",
                detail="Codigo nao encontrado",
                status_code=404,
            )

        data = doc.to_dict()
        status = data.get("status")

        if status == "verified":
            raise AppException(
                code="CODE_ALREADY_USED",
                detail="Codigo ja foi utilizado",
                status_code=400,
            )
        if status == "exhausted":
            raise AppException(
                code="CODE_EXHAUSTED",
                detail="Codigo invalidado por excesso de tentativas",
                status_code=400,
            )

        expires_at = datetime.fromisoformat(data["expiresAt"])
        if datetime.now(UTC) > expires_at:
            doc_ref.update({"status": "expired"})
            raise AppException(
                code="CODE_EXPIRED",
                detail="Codigo expirado",
                status_code=400,
            )

        if data.get("code") != code:
            attempts = data.get("attempts", 0) + 1
            remaining = MAX_ATTEMPTS - attempts
            if attempts >= MAX_ATTEMPTS:
                doc_ref.update({"attempts": attempts, "status": "exhausted"})
                new_code_id = self.create_and_send_code(
                    user_id=data["userId"],
                    email=data["email"],
                    method=data.get("method", "email"),
                )
                return {
                    "verified": False,
                    "exhausted": True,
                    "new_code_id": new_code_id,
                }
            doc_ref.update({"attempts": attempts})
            raise AppException(
                code="INVALID_CODE",
                detail=f"Codigo incorreto. {remaining} tentativa(s) restante(s).",
                status_code=400,
            )

        doc_ref.update({"status": "verified"})
        logger.info("verification_code_verified", code_id=code_id)
        return {"verified": True}

    def resend_code(
        self,
        code_id: str,
        method: str = "email",
        phone: str | None = None,
    ) -> str:
        doc_ref = self._db.collection(COLLECTION).document(code_id)
        doc = doc_ref.get()
        if not doc.exists:
            raise AppException(
                code="CODE_NOT_FOUND",
                detail="Codigo nao encontrado",
                status_code=404,
            )

        data = doc.to_dict()
        doc_ref.update({"status": "expired"})

        return self.create_and_send_code(
            user_id=data["userId"],
            email=data["email"],
            method=method,
            phone=phone,
        )

    def _check_rate_limit(self, email: str) -> None:
        one_hour_ago = datetime.now(UTC) - timedelta(hours=1)
        query = (
            self._db.collection(COLLECTION)
            .where(filter=FieldFilter("email", "==", email))
            .where(filter=FieldFilter("createdAt", ">", one_hour_ago.isoformat()))
        )
        count = len(list(query.stream()))
        if count >= MAX_CODES_PER_HOUR:
            raise AppException(
                code="RATE_LIMIT_EXCEEDED",
                detail="Muitas tentativas. Aguarde antes de solicitar novo codigo.",
                status_code=429,
            )

    def _invalidate_pending_codes(self, user_id: str) -> None:
        query = (
            self._db.collection(COLLECTION)
            .where(filter=FieldFilter("userId", "==", user_id))
            .where(filter=FieldFilter("status", "==", "pending"))
        )
        for doc in query.stream():
            doc.reference.update({"status": "expired"})
