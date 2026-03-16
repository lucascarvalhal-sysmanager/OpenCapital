from __future__ import annotations

import time
from datetime import UTC, datetime
from typing import Any

import httpx
import structlog
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.core.config import Settings, get_settings

logger = structlog.get_logger("pluggy_service")

API_KEY_TTL_SECONDS = 2 * 60 * 60  # 2 hours
API_KEY_REFRESH_MARGIN = 5 * 60  # refresh 5 min before expiry


class PluggyError(Exception):
    """Non-retryable Pluggy API error (4xx)."""


class PluggyTransientError(Exception):
    """Retryable Pluggy API error (5xx / timeout)."""


class PluggyService:
    """Encapsulates all communication with the Pluggy API."""

    def __init__(self, *, settings: Settings | None = None, db: Any = None) -> None:
        self._settings = settings or get_settings()
        self._base_url = (self._settings.pluggy_api_base_url or "https://api.pluggy.ai").rstrip("/")
        self._timeout = httpx.Timeout(10.0)
        self._db = db
        # Cached API key
        self._api_key: str | None = None
        self._api_key_expires_at: float = 0.0

    # ------------------------------------------------------------------
    # Authentication
    # ------------------------------------------------------------------

    def _authenticate(self) -> str:
        """Obtain or refresh API key from Pluggy."""
        now = time.monotonic()
        if self._api_key and now < self._api_key_expires_at:
            return self._api_key

        logger.info("pluggy_auth_requesting")
        try:
            with httpx.Client(timeout=self._timeout) as client:
                resp = client.post(
                    f"{self._base_url}/auth",
                    json={
                        "clientId": self._settings.pluggy_client_id or "",
                        "clientSecret": self._settings.pluggy_client_secret or "",
                    },
                )
        except (httpx.TimeoutException, httpx.ConnectError) as exc:
            raise PluggyTransientError(f"Auth connection error: {exc}") from exc

        if resp.status_code >= 500:
            raise PluggyTransientError(f"Auth {resp.status_code}: {resp.text[:200]}")
        if resp.status_code >= 400:
            raise PluggyError(f"Auth {resp.status_code}: {resp.text[:200]}")

        data = resp.json()
        self._api_key = data.get("apiKey", "")
        self._api_key_expires_at = now + API_KEY_TTL_SECONDS - API_KEY_REFRESH_MARGIN
        logger.info("pluggy_auth_success", api_key_tail=self._api_key[-8:] if self._api_key else "")
        return self._api_key

    # ------------------------------------------------------------------
    # HTTP helper
    # ------------------------------------------------------------------

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=4),
        retry=retry_if_exception_type(PluggyTransientError),
        reraise=True,
    )
    def _request(self, method: str, path: str, *, _retry_auth: bool = True, **kwargs: Any) -> dict:
        """Execute HTTP request with API key auth. Classifies errors as transient vs permanent."""
        api_key = self._authenticate()
        headers = {"X-API-KEY": api_key, "Content-Type": "application/json"}

        try:
            with httpx.Client(
                base_url=self._base_url,
                headers=headers,
                timeout=self._timeout,
            ) as client:
                resp = client.request(method, path, **kwargs)
        except (httpx.TimeoutException, httpx.ConnectError) as exc:
            raise PluggyTransientError(str(exc)) from exc

        # If 401, try refreshing the API key once
        if resp.status_code == 401 and _retry_auth:
            logger.warning("pluggy_auth_expired_refreshing")
            self._api_key = None
            self._api_key_expires_at = 0.0
            return self._request(method, path, _retry_auth=False, **kwargs)

        if resp.status_code >= 500:
            raise PluggyTransientError(f"Pluggy {resp.status_code}: {resp.text[:200]}")
        if resp.status_code >= 400:
            raise PluggyError(f"Pluggy {resp.status_code}: {resp.text[:200]}")

        if resp.status_code == 204:
            return {}
        return resp.json()

    # ------------------------------------------------------------------
    # Connect Token
    # ------------------------------------------------------------------

    def create_connect_token(self, user_id: str) -> str:
        """Generate a Connect Token scoped to the user. Returns the accessToken string."""
        data = self._request(
            "POST",
            "/connect_token",
            json={"options": {"clientUserId": user_id}},
        )
        access_token = data.get("accessToken", "")
        logger.info("pluggy_connect_token_created", user_id=user_id)
        return access_token

    # ------------------------------------------------------------------
    # Item Management
    # ------------------------------------------------------------------

    def register_item(self, user_id: str, item_id: str) -> dict:
        """Fetch item details from Pluggy API and save to Firestore."""
        data = self._request("GET", f"/items/{item_id}")

        now = datetime.now(UTC).isoformat()
        connector = data.get("connector", {})
        item_doc = {
            "item_id": item_id,
            "institution_name": connector.get("name", data.get("connector", {}).get("name", "")),
            "institution_logo": connector.get("institutionUrl") or connector.get("imageUrl"),
            "connector_id": connector.get("id", 0),
            "status": "connected",
            "pluggy_status": data.get("status", ""),
            "connected_at": now,
            "last_sync_at": data.get("lastUpdatedAt"),
            "disconnected_at": None,
            "error_message": None,
            "created_at": now,
            "updated_at": now,
        }

        db = self._get_db()
        db.collection("users").document(user_id).collection("pluggy_items").document(item_id).set(item_doc)

        institution = item_doc["institution_name"]
        logger.info("pluggy_item_registered", user_id=user_id, item_id=item_id, institution=institution)
        return item_doc

    def list_items(self, user_id: str) -> list[dict]:
        """List active (non-disconnected) Pluggy items for a user."""
        db = self._get_db()
        docs = (
            db.collection("users")
            .document(user_id)
            .collection("pluggy_items")
            .where("status", "!=", "disconnected")
            .stream()
        )
        return [doc.to_dict() for doc in docs]

    def disconnect_item(self, user_id: str, item_id: str) -> None:
        """Delete item on Pluggy API and soft-delete in Firestore."""
        try:
            self._request("DELETE", f"/items/{item_id}")
        except PluggyError:
            logger.warning("pluggy_item_delete_api_failed", item_id=item_id)
            # Continue with soft-delete even if Pluggy returns 4xx (item may already be gone)

        now = datetime.now(UTC).isoformat()
        db = self._get_db()
        db.collection("users").document(user_id).collection("pluggy_items").document(item_id).update({
            "status": "disconnected",
            "disconnected_at": now,
            "updated_at": now,
        })
        logger.info("pluggy_item_disconnected", user_id=user_id, item_id=item_id)

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _get_db(self) -> Any:
        if self._db is not None:
            return self._db
        from firebase_admin import firestore  # noqa: PLC0415
        self._db = firestore.client()
        return self._db
