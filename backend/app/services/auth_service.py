from __future__ import annotations

import secrets
from dataclasses import dataclass
from datetime import UTC, datetime

import structlog
from firebase_admin import auth, firestore

from app.core.config import Settings, get_settings
from app.core.firebase import get_firebase_app
from app.schemas.webhook import HotmartWebhookEvent

logger = structlog.get_logger("auth_service")


@dataclass(slots=True)
class StubEmailSender:
    def send_initial_credentials(self, *, email: str, temporary_password: str, request_id: str) -> None:
        return None


class ActiveCampaignEmailSender:
    """Adapter that wraps ActiveCampaignService to match the email_sender contract."""

    def __init__(self, *, settings: Settings | None = None) -> None:
        from app.services.activecampaign_service import ActiveCampaignService

        self._ac_service = ActiveCampaignService(settings=settings)

    def send_initial_credentials(self, *, email: str, temporary_password: str, request_id: str) -> None:
        self._ac_service.send_welcome_email(
            email=email,
            temporary_password=temporary_password,
        )


def _build_email_sender(settings: Settings) -> StubEmailSender | ActiveCampaignEmailSender:
    if settings.initial_credentials_email_provider == "activecampaign":
        return ActiveCampaignEmailSender(settings=settings)
    return StubEmailSender()


class HotmartWebhookService:
    def __init__(
        self,
        *,
        settings: Settings | None = None,
        auth_client=None,
        db_client=None,
        email_sender: StubEmailSender | ActiveCampaignEmailSender | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.auth_client = auth_client or auth
        self.db = db_client or firestore.client(app=get_firebase_app())
        self.email_sender = email_sender or _build_email_sender(self.settings)

    def process_hotmart_event(self, event: HotmartWebhookEvent, request_id: str) -> dict:
        if self._try_mark_event_processing(event.request_id):
            return {
                "request_id": event.request_id,
                "event_type": event.event_type,
                "status": "duplicate",
                "duplicate": True,
            }

        if event.is_purchase_approved():
            self._handle_purchase(event=event, request_id=request_id)
            status = "processed"
        elif event.is_cancellation():
            cancelled = self._handle_cancellation(event=event, request_id=request_id)
            status = "processed" if cancelled else "processed_user_not_found"
        else:
            status = "ignored"

        self._mark_event_done(event=event, request_id=request_id, status=status)
        return {"request_id": event.request_id, "event_type": event.event_type, "status": status, "duplicate": False}

    def _event_doc(self, request_id: str):
        return self.db.collection("webhook_events").document(request_id)

    def _try_mark_event_processing(self, request_id: str) -> bool:
        try:
            self._event_doc(request_id).create(
                {"status": "processing", "created_at": datetime.now(UTC).isoformat()}
            )
            return False
        except Exception as exc:  # pragma: no cover - depends on backend exception class
            if "alreadyexists" in exc.__class__.__name__.lower() or "alreadyexists" in str(exc).lower():
                return True
            raise

    def _mark_event_done(self, event: HotmartWebhookEvent, request_id: str, status: str) -> None:
        self._event_doc(event.request_id).set(
            {
                "status": status,
                "event_type": event.event_type,
                "processed_by_request_id": request_id,
                "updated_at": datetime.now(UTC).isoformat(),
                "payload": event.raw_payload,
            },
            merge=True,
        )

    def _handle_purchase(self, *, event: HotmartWebhookEvent, request_id: str) -> None:
        if not event.email:
            raise ValueError("Purchase event missing buyer email")

        user_not_found_error = getattr(self.auth_client, "UserNotFoundError", Exception)
        try:
            user = self.auth_client.get_user_by_email(event.email)
            temporary_password = None
        except user_not_found_error:
            temporary_password = secrets.token_urlsafe(12)
            user = self.auth_client.create_user(
                email=event.email,
                display_name=event.name,
                password=temporary_password,
            )

        claims = dict(getattr(user, "custom_claims", {}) or {})
        claims["role"] = claims.get("role", "trader")
        claims["subscription"] = "active"
        self.auth_client.set_custom_user_claims(user.uid, claims)

        user_doc = self.db.collection("users").document(user.uid)
        user_doc.set(
            {
                "uid": user.uid,
                "email": event.email,
                "name": event.name,
                "subscription_status": "active",
                "updated_at": datetime.now(UTC).isoformat(),
            },
            merge=True,
        )
        if event.subscription_id:
            user_doc.collection("subscriptions").document(event.subscription_id).set(
                {
                    "subscription_id": event.subscription_id,
                    "status": "active",
                    "event_type": event.event_type,
                    "transaction_id": event.transaction_id,
                    "updated_at": datetime.now(UTC).isoformat(),
                },
                merge=True,
            )

        if temporary_password:
            try:
                self.email_sender.send_initial_credentials(
                    email=event.email,
                    temporary_password=temporary_password,
                    request_id=request_id,
                )
                logger.info(
                    "welcome_email_sent",
                    email=event.email,
                    request_id=request_id,
                )
            except Exception:
                logger.error(
                    "welcome_email_failed",
                    email=event.email,
                    request_id=request_id,
                    exc_info=True,
                )

    def _handle_cancellation(self, *, event: HotmartWebhookEvent, request_id: str) -> bool:
        user_not_found_error = getattr(self.auth_client, "UserNotFoundError", Exception)
        if event.user_id:
            try:
                user = self.auth_client.get_user(event.user_id)
            except user_not_found_error:
                return False
        elif event.email:
            try:
                user = self.auth_client.get_user_by_email(event.email)
            except user_not_found_error:
                return False
        else:
            raise ValueError("Cancellation event missing user reference")

        claims = dict(getattr(user, "custom_claims", {}) or {})
        claims["role"] = claims.get("role", "trader")
        claims["subscription"] = "cancelled"
        self.auth_client.set_custom_user_claims(user.uid, claims)

        user_doc = self.db.collection("users").document(user.uid)
        user_doc.set(
            {
                "uid": user.uid,
                "email": getattr(user, "email", event.email),
                "subscription_status": "cancelled",
                "updated_at": datetime.now(UTC).isoformat(),
                "updated_by_request_id": request_id,
            },
            merge=True,
        )
        if event.subscription_id:
            user_doc.collection("subscriptions").document(event.subscription_id).set(
                {
                    "subscription_id": event.subscription_id,
                    "status": "cancelled",
                    "event_type": event.event_type,
                    "updated_at": datetime.now(UTC).isoformat(),
                },
                merge=True,
            )
        return True
