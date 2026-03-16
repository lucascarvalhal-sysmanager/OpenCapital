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
    # Investments & Transactions
    # ------------------------------------------------------------------

    def _fetch_paginated(self, path: str, params: dict | None = None) -> list[dict]:
        """Fetch all pages from a paginated Pluggy endpoint."""
        all_results: list[dict] = []
        page = 1
        while True:
            p = {**(params or {}), "page": page, "pageSize": 100}
            data = self._request("GET", path, params=p)
            results = data.get("results", [])
            all_results.extend(results)
            total_pages = data.get("totalPages", 1)
            if page >= total_pages:
                break
            page += 1
        return all_results

    def fetch_investments(self, item_id: str) -> list[dict]:
        """Fetch all investments for an item from Pluggy API."""
        return self._fetch_paginated("/investments", params={"itemId": item_id})

    def fetch_investment_transactions(self, investment_id: str) -> list[dict]:
        """Fetch all transactions for an investment from Pluggy API."""
        return self._fetch_paginated(f"/investments/{investment_id}/transactions")

    def sync_item_investments(self, user_id: str, item_id: str) -> dict:
        """Sync investments and transactions for a single item."""
        db = self._get_db()
        now = datetime.now(UTC).isoformat()

        # Check item status on Pluggy
        try:
            item_data = self._request("GET", f"/items/{item_id}")
        except (PluggyError, PluggyTransientError) as exc:
            logger.error("pluggy_sync_item_check_failed", user_id=user_id, item_id=item_id, error=str(exc))
            self._mark_item_error(db, user_id, item_id, str(exc), now)
            return {"investments_count": 0, "transactions_count": 0, "status": "error"}

        pluggy_status = item_data.get("status", "")
        error_statuses = {"LOGIN_ERROR", "OUTDATED", "WAITING_USER_INPUT"}
        if pluggy_status in error_statuses:
            msg = f"Item status: {pluggy_status}"
            logger.warning("pluggy_sync_skipped_bad_status", user_id=user_id, item_id=item_id, status=pluggy_status)
            self._mark_item_error(db, user_id, item_id, msg, now)
            return {"investments_count": 0, "transactions_count": 0, "status": "error"}

        # Fetch and save investments
        try:
            raw_investments = self.fetch_investments(item_id)
        except (PluggyError, PluggyTransientError) as exc:
            logger.error("pluggy_sync_fetch_investments_failed", user_id=user_id, item_id=item_id, error=str(exc))
            self._mark_item_error(db, user_id, item_id, str(exc), now)
            return {"investments_count": 0, "transactions_count": 0, "status": "error"}

        total_transactions = 0
        for inv in raw_investments:
            inv_id = inv.get("id", "")
            inv_doc = {
                "investment_id": inv_id,
                "item_id": item_id,
                "name": inv.get("name", ""),
                "type": inv.get("type", ""),
                "subtype": inv.get("subtype"),
                "amount": inv.get("amount", 0),
                "balance": inv.get("balance", 0),
                "amount_original": inv.get("amountOriginal"),
                "amount_profit": inv.get("amountProfit"),
                "currency_code": inv.get("currencyCode", "BRL"),
                "value": inv.get("value"),
                "quantity": inv.get("quantity"),
                "rate": inv.get("rate"),
                "rate_type": inv.get("rateType"),
                "annual_rate": inv.get("annualRate"),
                "status": inv.get("status", "ACTIVE"),
                "due_date": inv.get("dueDate"),
                "issuer": inv.get("issuer"),
                "institution_name": (inv.get("institution") or {}).get("name"),
                "last_sync_at": now,
                "updated_at": now,
            }
            inv_ref = db.collection("users").document(user_id).collection("investments").document(inv_id)
            # Merge to preserve created_at on updates
            existing = inv_ref.get()
            if not existing.exists:
                inv_doc["created_at"] = now
            inv_ref.set(inv_doc, merge=True)

            # Fetch and save transactions for this investment
            try:
                raw_txns = self.fetch_investment_transactions(inv_id)
            except (PluggyError, PluggyTransientError):
                logger.warning("pluggy_sync_txn_fetch_failed", investment_id=inv_id)
                continue

            for txn in raw_txns:
                txn_id = txn.get("id") or f"{inv_id}_{txn.get('date', '')}_{txn.get('type', '')}"
                txn_doc = {
                    "investment_id": inv_id,
                    "item_id": item_id,
                    "type": txn.get("type", ""),
                    "amount": txn.get("amount", 0),
                    "date": txn.get("date", ""),
                    "trade_date": txn.get("tradeDate"),
                    "quantity": txn.get("quantity"),
                    "value": txn.get("value"),
                    "description": txn.get("description"),
                    "created_at": now,
                }
                (
                    db.collection("users").document(user_id)
                    .collection("investment_transactions").document(txn_id)
                    .set(txn_doc, merge=True)
                )
                total_transactions += 1

        # Update item last_sync_at
        (
            db.collection("users").document(user_id)
            .collection("pluggy_items").document(item_id)
            .update({"last_sync_at": now, "status": "connected", "error_message": None, "updated_at": now})
        )

        logger.info(
            "pluggy_sync_item_success",
            user_id=user_id,
            item_id=item_id,
            investments=len(raw_investments),
            transactions=total_transactions,
        )
        return {
            "investments_count": len(raw_investments),
            "transactions_count": total_transactions,
            "status": "success",
        }

    def sync_all_items(self) -> dict:
        """Sync investments for all active items across all users."""
        db = self._get_db()
        users_processed = 0
        items_synced = 0
        items_errored = 0

        for user_doc in db.collection("users").stream():
            user_id = user_doc.id
            items = list(
                db.collection("users").document(user_id)
                .collection("pluggy_items")
                .where("status", "!=", "disconnected")
                .stream()
            )
            if not items:
                continue

            users_processed += 1
            for item_doc in items:
                item = item_doc.to_dict()
                item_id = item.get("item_id", item_doc.id)
                try:
                    result = self.sync_item_investments(user_id, item_id)
                    if result["status"] == "success":
                        items_synced += 1
                    else:
                        items_errored += 1
                except Exception:
                    items_errored += 1
                    logger.exception("pluggy_sync_all_item_error", user_id=user_id, item_id=item_id)

        logger.info(
            "pluggy_sync_all_complete",
            users=users_processed,
            synced=items_synced,
            errored=items_errored,
        )
        return {
            "users_processed": users_processed,
            "items_synced": items_synced,
            "items_errored": items_errored,
        }

    # ------------------------------------------------------------------
    # Read-only queries (for frontend)
    # ------------------------------------------------------------------

    def list_investments(self, user_id: str) -> list[dict]:
        """List all active investments for a user."""
        db = self._get_db()
        docs = (
            db.collection("users").document(user_id)
            .collection("investments")
            .where("status", "==", "ACTIVE")
            .stream()
        )
        return [{"investment_id": doc.id, **doc.to_dict()} for doc in docs]

    def list_transactions(
        self,
        user_id: str,
        *,
        period: str = "all",
        item_id: str | None = None,
    ) -> list[dict]:
        """List investment transactions with optional filters."""
        db = self._get_db()
        ref = (
            db.collection("users").document(user_id)
            .collection("investment_transactions")
        )
        docs = list(ref.stream())

        results = []
        cutoff = self._period_cutoff(period)
        for doc in docs:
            data = doc.to_dict()
            data["transaction_id"] = doc.id
            if item_id and data.get("item_id") != item_id:
                continue
            if cutoff and data.get("date", "") < cutoff:
                continue
            results.append(data)

        results.sort(key=lambda t: t.get("date", ""), reverse=True)
        return results

    def get_portfolio_summary(self, user_id: str) -> dict:
        """Get consolidated portfolio summary."""
        investments = self.list_investments(user_id)
        total_balance = 0.0
        type_map: dict[str, dict] = {}
        institutions: set[str] = set()

        for inv in investments:
            balance = inv.get("balance", 0) or 0
            total_balance += balance
            inv_type = inv.get("type", "OTHER")
            if inv_type not in type_map:
                type_map[inv_type] = {"balance": 0.0, "count": 0}
            type_map[inv_type]["balance"] += balance
            type_map[inv_type]["count"] += 1
            inst = inv.get("institution_name")
            if inst:
                institutions.add(inst)

        type_labels = {
            "FIXED_INCOME": "Renda Fixa",
            "SECURITY": "Titulos",
            "MUTUAL_FUND": "Fundos",
            "EQUITY": "Acoes",
            "ETF": "ETFs",
            "COE": "COE",
        }
        by_type = [
            {
                "type": t,
                "label": type_labels.get(t, t),
                "balance": info["balance"],
                "count": info["count"],
            }
            for t, info in sorted(
                type_map.items(),
                key=lambda x: x[1]["balance"],
                reverse=True,
            )
        ]

        return {
            "total_balance": total_balance,
            "by_type": by_type,
            "institutions_count": len(institutions),
            "investments_count": len(investments),
        }

    @staticmethod
    def _period_cutoff(period: str) -> str | None:
        """Return ISO date string cutoff for a period filter."""
        from datetime import timedelta  # noqa: PLC0415

        now = datetime.now(UTC)
        mapping = {"7d": 7, "30d": 30, "90d": 90}
        if period in mapping:
            dt = now - timedelta(days=mapping[period])
            return dt.isoformat()
        if period == "ytd":
            return datetime(now.year, 1, 1, tzinfo=UTC).isoformat()
        return None  # "all"

    # ------------------------------------------------------------------
    # Portfolio macrotheme mapping (for Klarifeed correlation)
    # ------------------------------------------------------------------

    _TYPE_TO_MACROTHEME: dict[str, str] = {
        "EQUITY": "equities",
        "ETF": "equities",
        "FIXED_INCOME": "fixed-income",
        "SECURITY": "fixed-income",
        "MUTUAL_FUND": "macro",
        "COE": "macro",
    }

    def get_portfolio_macrothemes(self, user_id: str) -> list[str]:
        """Return unique macrothemes derived from the user's investment types."""
        investments = self.list_investments(user_id)
        themes: set[str] = set()
        for inv in investments:
            inv_type = inv.get("type", "")
            macro = self._TYPE_TO_MACROTHEME.get(inv_type)
            if macro:
                themes.add(macro)
        return sorted(themes)

    def get_pluggy_balance_cents(self, user_id: str) -> int | None:
        """Return total Pluggy balance in cents, or None if no investments."""
        investments = self.list_investments(user_id)
        if not investments:
            return None
        total = sum(inv.get("balance", 0) or 0 for inv in investments)
        return int(round(total * 100))

    def get_last_sync_at(self, user_id: str) -> str | None:
        """Return the most recent last_sync_at across all pluggy items."""
        db = self._get_db()
        docs = (
            db.collection("users").document(user_id)
            .collection("pluggy_items")
            .where("status", "!=", "disconnected")
            .stream()
        )
        latest: str | None = None
        for doc in docs:
            data = doc.to_dict()
            sync_at = data.get("last_sync_at")
            if sync_at and (not latest or sync_at > latest):
                latest = sync_at
        return latest

    @staticmethod
    def _mark_item_error(db: Any, user_id: str, item_id: str, error_msg: str, now: str) -> None:
        """Mark item with error status in Firestore."""
        (
            db.collection("users").document(user_id)
            .collection("pluggy_items").document(item_id)
            .update({"status": "error", "error_message": error_msg, "updated_at": now})
        )

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _get_db(self) -> Any:
        if self._db is not None:
            return self._db
        from firebase_admin import firestore  # noqa: PLC0415
        self._db = firestore.client()
        return self._db
