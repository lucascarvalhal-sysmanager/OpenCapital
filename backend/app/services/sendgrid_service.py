from __future__ import annotations

import structlog
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.core.config import Settings, get_settings

logger = structlog.get_logger("sendgrid_service")


class SendGridError(Exception):
    """Raised when SendGrid API returns a non-retryable error (4xx)."""


class SendGridTransientError(Exception):
    """Raised on 5xx / timeout — eligible for retry."""


class SendGridService:
    """Encapsulates all communication with the SendGrid API v3."""

    def __init__(self, *, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._api_key = self._settings.sendgrid_api_key or ""
        self._from_email = self._settings.sendgrid_from_email or ""

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def send_welcome_email(
        self, *, email: str, user_name: str | None = None
    ) -> dict:
        template_id = self._settings.sendgrid_welcome_template_id
        if not template_id:
            logger.warning("sendgrid_welcome_template_not_configured")
            return {"status": "skipped", "reason": "no_template_id"}

        data = {}
        if user_name:
            data["name"] = user_name

        self._send_email(to_email=email, template_id=template_id, dynamic_data=data)
        logger.info("welcome_email_sent", email=email)
        return {"status": "sent", "template_id": template_id}

    def send_password_reset_email(
        self, *, email: str, reset_link: str, user_name: str | None = None
    ) -> dict:
        template_id = self._settings.sendgrid_reset_template_id
        if not template_id:
            raise SendGridError("Reset template ID not configured")

        data = {"reset_link": reset_link}
        if user_name:
            data["name"] = user_name

        self._send_email(to_email=email, template_id=template_id, dynamic_data=data)
        logger.info("password_reset_email_sent", email=email)
        return {"status": "sent", "template_id": template_id}

    def send_payment_confirmation_email(
        self,
        *,
        email: str,
        user_name: str | None = None,
        product_name: str | None = None,
        amount: int | None = None,
    ) -> dict:
        template_id = self._settings.sendgrid_payment_confirmation_template_id
        if not template_id:
            logger.warning("sendgrid_payment_confirmation_template_not_configured")
            return {"status": "skipped", "reason": "no_template_id"}

        data = {}
        if user_name:
            data["name"] = user_name
        if product_name:
            data["product_name"] = product_name
        if amount is not None:
            data["amount"] = f"R$ {amount / 100:.2f}"

        self._send_email(to_email=email, template_id=template_id, dynamic_data=data)
        logger.info("payment_confirmation_email_sent", email=email)
        return {"status": "sent", "template_id": template_id}

    def send_login_code_email(self, *, email: str, code: str) -> dict:
        template_id = self._settings.sendgrid_login_code_template_id
        if not template_id:
            raise SendGridError("Login code template ID not configured")

        self._send_email(
            to_email=email, template_id=template_id, dynamic_data={"code": code}
        )
        logger.info("login_code_email_sent", email=email)
        return {"status": "sent", "template_id": template_id}

    def send_device_alert_email(
        self, *, email: str, device_name: str, user_name: str | None = None
    ) -> dict:
        template_id = self._settings.sendgrid_device_alert_template_id
        if not template_id:
            logger.warning("sendgrid_device_alert_template_not_configured")
            return {"status": "skipped", "reason": "no_template_id"}

        data = {"device_name": device_name}
        if user_name:
            data["name"] = user_name

        self._send_email(to_email=email, template_id=template_id, dynamic_data=data)
        logger.info("device_alert_email_sent", email=email, device_name=device_name)
        return {"status": "sent", "template_id": template_id}

    def send_login_code_whatsapp(self, *, phone: str, code: str) -> dict:
        whatsapp_from = self._settings.sendgrid_whatsapp_from
        if not whatsapp_from:
            logger.warning("sendgrid_whatsapp_from_not_configured")
            return {"status": "skipped", "reason": "no_whatsapp_from"}

        try:
            sg = SendGridAPIClient(self._api_key)
            # SendGrid WhatsApp uses the mail/send endpoint with a whatsapp channel
            message = Mail(from_email=whatsapp_from, to_emails=phone)
            message.dynamic_template_data = {"code": code}
            template_id = self._settings.sendgrid_login_code_template_id
            if template_id:
                message.template_id = template_id
            response = sg.send(message)
            status_code = response.status_code
        except Exception as exc:
            raise SendGridTransientError(f"WhatsApp send failed: {exc}") from exc

        if status_code >= 500:
            raise SendGridTransientError(f"SendGrid WhatsApp {status_code}")
        if status_code >= 400:
            raise SendGridError(f"SendGrid WhatsApp {status_code}")

        logger.info("login_code_whatsapp_sent", phone=phone)
        return {"status": "sent", "method": "whatsapp"}

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=4),
        retry=retry_if_exception_type(SendGridTransientError),
        reraise=True,
    )
    def _send_email(
        self, *, to_email: str, template_id: str, dynamic_data: dict | None = None
    ) -> int:
        """Send email via SendGrid Dynamic Template. Returns status code."""
        try:
            sg = SendGridAPIClient(self._api_key)
            message = Mail(from_email=self._from_email, to_emails=to_email)
            message.template_id = template_id
            if dynamic_data:
                message.dynamic_template_data = dynamic_data
            response = sg.send(message)
            status_code = response.status_code
        except SendGridTransientError:
            raise
        except SendGridError:
            raise
        except Exception as exc:
            raise SendGridTransientError(f"SendGrid request failed: {exc}") from exc

        if status_code >= 500:
            raise SendGridTransientError(
                f"SendGrid {status_code}"
            )
        if status_code >= 400:
            raise SendGridError(f"SendGrid {status_code}")

        return status_code
