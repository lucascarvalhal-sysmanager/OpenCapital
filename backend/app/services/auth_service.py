from __future__ import annotations

from dataclasses import dataclass

from app.core.config import Settings


@dataclass(slots=True)
class StubEmailSender:
    def send_initial_credentials(self, *, email: str, temporary_password: str, request_id: str) -> None:
        return None


class SendGridEmailSender:
    """Adapter that wraps SendGridService to match the email_sender contract."""

    def __init__(self, *, settings: Settings | None = None) -> None:
        from app.services.sendgrid_service import SendGridService

        self._sg_service = SendGridService(settings=settings)

    def send_initial_credentials(self, *, email: str, temporary_password: str, request_id: str) -> None:
        self._sg_service.send_welcome_email(email=email)


def _build_email_sender(settings: Settings) -> StubEmailSender | SendGridEmailSender:
    if settings.initial_credentials_email_provider == "sendgrid":
        return SendGridEmailSender(settings=settings)
    return StubEmailSender()
