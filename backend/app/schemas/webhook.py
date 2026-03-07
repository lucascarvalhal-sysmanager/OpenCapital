from __future__ import annotations

from pydantic import BaseModel, ConfigDict, field_validator, model_validator


def _find_first_in_tree(node, keys: set[str]):
    if isinstance(node, dict):
        for key, value in node.items():
            if key.lower() in keys and value not in (None, ""):
                return value
            found = _find_first_in_tree(value, keys)
            if found not in (None, ""):
                return found
    elif isinstance(node, list):
        for item in node:
            found = _find_first_in_tree(item, keys)
            if found not in (None, ""):
                return found
    return None


class HotmartWebhookEvent(BaseModel):
    model_config = ConfigDict(extra="allow")

    request_id: str
    event_type: str
    email: str | None = None
    name: str | None = None
    subscription_id: str | None = None
    transaction_id: str | None = None
    user_id: str | None = None
    raw_payload: dict

    @field_validator("request_id", "event_type", "subscription_id", "transaction_id", "user_id", mode="before")
    @classmethod
    def coerce_scalar_to_str(cls, value):
        if value is None:
            return None
        if isinstance(value, (str, int, float, bool)):
            return str(value)
        return value

    @model_validator(mode="before")
    @classmethod
    def normalize_payload(cls, value: dict):
        if not isinstance(value, dict):
            return value

        payload = dict(value)
        data = payload.get("data") or {}
        buyer = payload.get("buyer") or {}
        subscriber = payload.get("subscriber") or {}
        purchaser = payload.get("purchaser") or {}
        user = payload.get("user") or {}
        subscription = payload.get("subscription") or {}
        purchase = payload.get("purchase") or {}
        data_subscription = data.get("subscription") or {}
        data_purchase = data.get("purchase") or {}

        request_id = (
            payload.get("request_id")
            or payload.get("event_id")
            or payload.get("id")
            or payload.get("transaction")
            or data.get("request_id")
            or data.get("id")
            or purchase.get("transaction")
            or _find_first_in_tree(payload, {"request_id", "event_id", "transaction_id", "transaction"})
        )
        event_type = (
            payload.get("event")
            or payload.get("event_type")
            or payload.get("type")
            or data.get("event")
            or data.get("event_type")
            or data.get("type")
        )
        email = (
            payload.get("email")
            or payload.get("buyer_email")
            or payload.get("subscriber_email")
            or payload.get("checkout_email")
            or buyer.get("email")
            or subscriber.get("email")
            or purchaser.get("email")
            or user.get("email")
            or _find_first_in_tree(
                payload,
                {"email", "buyer_email", "subscriber_email", "checkout_email", "purchase_email", "user_email"},
            )
        )
        name = (
            payload.get("name")
            or buyer.get("name")
            or subscriber.get("name")
            or purchaser.get("name")
            or user.get("name")
            or _find_first_in_tree(payload, {"name", "buyer_name", "subscriber_name", "user_name"})
        )
        subscription_id = (
            payload.get("subscription_id")
            or payload.get("subscriber_code")
            or data.get("subscription_id")
            or data.get("subscriber_code")
            or subscription.get("id")
            or data_subscription.get("id")
            or purchase.get("subscription_id")
            or purchase.get("subscription", {}).get("id")
            or data_purchase.get("subscription_id")
            or data_purchase.get("subscription", {}).get("id")
            or _find_first_in_tree(payload, {"subscription_id", "subscription_code", "subscriber_code"})
        )
        transaction_id = (
            payload.get("transaction_id")
            or data.get("transaction_id")
            or purchase.get("transaction")
            or data_purchase.get("transaction")
            or _find_first_in_tree(payload, {"transaction", "transaction_id", "purchase_id"})
        )
        user_id = (
            payload.get("user_id")
            or data.get("user_id")
            or user.get("id")
            or subscriber.get("id")
            or _find_first_in_tree(payload, {"user_id", "uid", "firebase_uid", "subscriber_id", "buyer_id"})
        )

        return {
            "request_id": request_id,
            "event_type": str(event_type).strip().lower() if event_type else None,
            "email": email,
            "name": name,
            "subscription_id": subscription_id,
            "transaction_id": transaction_id,
            "user_id": user_id,
            "raw_payload": payload,
        }

    def is_purchase_approved(self) -> bool:
        return self.event_type in {"purchase_approved", "purchase.approved", "approved_purchase"}

    def is_cancellation(self) -> bool:
        return self.event_type in {
            "subscription_canceled",
            "subscription_cancelled",
            "subscription_cancellation",
            "subscription_expired",
            "purchase_canceled",
            "purchase_cancelled",
            "purchase_expired",
            "subscription.canceled",
            "subscription.cancelled",
            "subscription.cancellation",
            "subscription.expired",
            "purchase.expired",
        }
