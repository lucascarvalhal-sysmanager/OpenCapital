from __future__ import annotations

import httpx
import structlog
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.core.config import Settings, get_settings

logger = structlog.get_logger("activecampaign_service")


class ActiveCampaignError(Exception):
    """Raised when ActiveCampaign API returns a non-retryable error."""


class ActiveCampaignTransientError(Exception):
    """Raised on 5xx / timeout — eligible for retry."""


class ActiveCampaignService:
    """Encapsulates all communication with the ActiveCampaign v3 API."""

    def __init__(self, *, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        base = (self._settings.activecampaign_api_url or "").rstrip("/")
        self._base_url = f"{base}/api/3"
        self._headers = {
            "Api-Token": self._settings.activecampaign_api_key or "",
            "Content-Type": "application/json",
        }
        self._timeout = httpx.Timeout(10.0)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def send_welcome_email(
        self,
        *,
        email: str,
        temporary_password: str,
        user_name: str | None = None,
    ) -> dict:
        """Create/update contact, set temp password field, and tag for automation.

        Returns dict with contact_id and tag result on success.
        Raises ActiveCampaignError or ActiveCampaignTransientError on failure.
        """
        contact_id = self.create_or_update_contact(
            email=email, first_name=user_name or ""
        )

        field_id = self._settings.activecampaign_temp_password_field_id
        if field_id:
            self._set_contact_field(
                contact_id=contact_id,
                field_id=field_id,
                value=temporary_password,
            )

        tag_id = self._settings.activecampaign_welcome_tag_id
        if tag_id:
            self._add_tag(contact_id=contact_id, tag_id=tag_id)

        logger.info(
            "welcome_email_triggered",
            email=email,
            contact_id=contact_id,
            tag_id=tag_id,
        )
        return {"contact_id": contact_id, "tag_id": tag_id}

    def send_password_reset_email(
        self,
        *,
        email: str,
        reset_link: str,
        user_name: str | None = None,
    ) -> dict:
        """Sync contact, set RESET_LINK field, and tag for reset automation.

        Returns dict with contact_id on success.
        Raises ActiveCampaignError or ActiveCampaignTransientError on failure.
        """
        contact_id = self.create_or_update_contact(
            email=email, first_name=user_name or ""
        )

        field_id = self._settings.activecampaign_reset_link_field_id
        if field_id:
            self._set_contact_field(
                contact_id=contact_id,
                field_id=field_id,
                value=reset_link,
            )

        tag_id = self._settings.activecampaign_reset_tag_id
        if tag_id:
            self._add_tag(contact_id=contact_id, tag_id=tag_id)

        logger.info(
            "password_reset_email_triggered",
            email=email,
            contact_id=contact_id,
            tag_id=tag_id,
        )
        return {"contact_id": contact_id, "tag_id": tag_id}

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=4),
        retry=retry_if_exception_type(ActiveCampaignTransientError),
        reraise=True,
    )
    def create_or_update_contact(
        self, *, email: str, first_name: str = ""
    ) -> str:
        """Sync (upsert) a contact in ActiveCampaign. Returns contact ID."""
        payload = {"contact": {"email": email}}
        if first_name:
            payload["contact"]["firstName"] = first_name

        resp = self._request("POST", "/contact/sync", json=payload)
        contact_id = resp.get("contact", {}).get("id")
        if not contact_id:
            raise ActiveCampaignError(
                f"No contact ID in response: {resp}"
            )
        return str(contact_id)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=4),
        retry=retry_if_exception_type(ActiveCampaignTransientError),
        reraise=True,
    )
    def _set_contact_field(
        self, *, contact_id: str, field_id: str, value: str
    ) -> None:
        self._request(
            "POST",
            "/fieldValues",
            json={
                "fieldValue": {
                    "contact": contact_id,
                    "field": field_id,
                    "value": value,
                }
            },
        )

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=4),
        retry=retry_if_exception_type(ActiveCampaignTransientError),
        reraise=True,
    )
    def _add_tag(self, *, contact_id: str, tag_id: str) -> None:
        self._request(
            "POST",
            "/contactTags",
            json={
                "contactTag": {
                    "contact": contact_id,
                    "tag": tag_id,
                }
            },
        )

    def _request(self, method: str, path: str, **kwargs) -> dict:
        """Execute HTTP request, classifying errors as transient vs permanent."""
        try:
            with httpx.Client(
                base_url=self._base_url,
                headers=self._headers,
                timeout=self._timeout,
            ) as client:
                resp = client.request(method, path, **kwargs)
        except (httpx.TimeoutException, httpx.ConnectError) as exc:
            raise ActiveCampaignTransientError(str(exc)) from exc

        if resp.status_code >= 500:
            raise ActiveCampaignTransientError(
                f"ActiveCampaign {resp.status_code}: {resp.text[:200]}"
            )
        if resp.status_code >= 400:
            raise ActiveCampaignError(
                f"ActiveCampaign {resp.status_code}: {resp.text[:200]}"
            )
        return resp.json()
