from __future__ import annotations

from dataclasses import dataclass

from app.core.config import Settings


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
