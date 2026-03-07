from __future__ import annotations

from types import SimpleNamespace

from app.schemas.webhook import HotmartWebhookEvent
from app.services.auth_service import HotmartWebhookService


class FakeAuthClient:
    class UserNotFoundError(Exception):
        pass

    def __init__(self) -> None:
        self.by_email: dict[str, SimpleNamespace] = {}
        self.by_uid: dict[str, SimpleNamespace] = {}
        self.created_users: list[str] = []
        self.claims_updates: list[tuple[str, dict]] = []

    def get_user_by_email(self, email: str):
        user = self.by_email.get(email)
        if not user:
            raise self.UserNotFoundError()
        return user

    def create_user(self, *, email: str, display_name: str | None = None, password: str):
        user = SimpleNamespace(
            uid=f"uid-{len(self.by_uid) + 1}",
            email=email,
            display_name=display_name,
            custom_claims={},
        )
        self.by_email[email] = user
        self.by_uid[user.uid] = user
        self.created_users.append(email)
        return user

    def get_user(self, uid: str):
        user = self.by_uid.get(uid)
        if not user:
            raise self.UserNotFoundError()
        return user

    def set_custom_user_claims(self, uid: str, claims: dict):
        user = self.by_uid[uid]
        user.custom_claims = dict(claims)
        self.claims_updates.append((uid, dict(claims)))


class FakeSnapshot:
    def __init__(self, exists: bool):
        self.exists = exists


class FakeDoc:
    def __init__(self, path: str, store: dict[str, dict]):
        self.path = path
        self.store = store

    def get(self):
        return FakeSnapshot(self.path in self.store)

    def create(self, payload: dict):
        if self.path in self.store:
            raise RuntimeError("AlreadyExists")
        self.store[self.path] = dict(payload)

    def set(self, payload: dict, merge: bool = False):
        current = self.store.get(self.path, {})
        self.store[self.path] = {**current, **payload} if merge else dict(payload)

    def collection(self, name: str):
        return FakeCollection(f"{self.path}/{name}", self.store)


class FakeCollection:
    def __init__(self, prefix: str, store: dict[str, dict]):
        self.prefix = prefix
        self.store = store

    def document(self, doc_id: str):
        return FakeDoc(f"{self.prefix}/{doc_id}", self.store)


class FakeDB:
    def __init__(self) -> None:
        self.store: dict[str, dict] = {}

    def collection(self, name: str):
        return FakeCollection(name, self.store)


class FakeEmailSender:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    def send_initial_credentials(self, *, email: str, temporary_password: str, request_id: str) -> None:
        self.calls.append((email, temporary_password))


def test_purchase_flow_is_idempotent_and_sets_claims() -> None:
    auth_client = FakeAuthClient()
    db = FakeDB()
    email_sender = FakeEmailSender()
    service = HotmartWebhookService(auth_client=auth_client, db_client=db, email_sender=email_sender)
    event = HotmartWebhookEvent.model_validate(
        {
            "request_id": "req-001",
            "event": "PURCHASE_APPROVED",
            "buyer": {"email": "trader@example.com", "name": "Trader One"},
            "subscription_id": "sub-001",
        }
    )

    first = service.process_hotmart_event(event, request_id="req-001")
    second = service.process_hotmart_event(event, request_id="req-001")

    assert first["duplicate"] is False
    assert second["duplicate"] is True
    assert auth_client.created_users == ["trader@example.com"]
    assert any(claims["subscription"] == "active" for _, claims in auth_client.claims_updates)
    assert len(email_sender.calls) == 1


def test_cancellation_preserves_role_and_cancels_subscription() -> None:
    auth_client = FakeAuthClient()
    user = SimpleNamespace(
        uid="uid-9",
        email="trader@example.com",
        display_name="Trader",
        custom_claims={"role": "trader", "must_change_password": True, "subscription": "active"},
    )
    auth_client.by_email[user.email] = user
    auth_client.by_uid[user.uid] = user
    db = FakeDB()
    service = HotmartWebhookService(auth_client=auth_client, db_client=db)
    event = HotmartWebhookEvent.model_validate(
        {
            "request_id": "req-cancel-1",
            "event": "SUBSCRIPTION_CANCELED",
            "buyer": {"email": "trader@example.com"},
            "subscription_id": "sub-001",
        }
    )

    result = service.process_hotmart_event(event, request_id="req-cancel-1")

    assert result["duplicate"] is False
    uid, claims = auth_client.claims_updates[-1]
    assert uid == "uid-9"
    assert claims["role"] == "trader"
    assert claims["must_change_password"] is True
    assert claims["subscription"] == "cancelled"


def test_cancellation_without_existing_user_is_non_fatal() -> None:
    auth_client = FakeAuthClient()
    db = FakeDB()
    service = HotmartWebhookService(auth_client=auth_client, db_client=db)
    event = HotmartWebhookEvent.model_validate(
        {
            "request_id": "req-cancel-missing-1",
            "event": "SUBSCRIPTION_CANCELLATION",
            "buyer": {"email": "missing@example.com"},
            "subscription_id": "sub-404",
        }
    )

    result = service.process_hotmart_event(event, request_id="req-cancel-missing-1")

    assert result["status"] == "processed_user_not_found"
    assert result["duplicate"] is False
    assert auth_client.claims_updates == []


def test_hotmart_event_aliases_subscription_cancellation_and_purchase_expired() -> None:
    subscription_cancellation = HotmartWebhookEvent.model_validate(
        {
            "request_id": "req-alias-1",
            "event": "SUBSCRIPTION_CANCELLATION",
            "buyer": {"email": "trader@example.com"},
        }
    )
    purchase_expired = HotmartWebhookEvent.model_validate(
        {
            "request_id": "req-alias-2",
            "event": "PURCHASE_EXPIRED",
            "buyer": {"email": "trader@example.com"},
        }
    )

    assert subscription_cancellation.is_cancellation() is True
    assert purchase_expired.is_cancellation() is True


def test_hotmart_event_extracts_nested_hotmart_payload_fields() -> None:
    event = HotmartWebhookEvent.model_validate(
        {
            "event": "PURCHASE_APPROVED",
            "data": {
                "id": "evt-123",
                "buyer": {"checkout_email": "nested@example.com", "name": "Nested User"},
                "subscription": {"id": "sub-xyz"},
                "purchase": {"transaction": "txn-1"},
            },
        }
    )

    assert event.request_id == "evt-123"
    assert event.email == "nested@example.com"
    assert event.name == "Nested User"
    assert event.subscription_id == "sub-xyz"
    assert event.transaction_id == "txn-1"


def test_hotmart_event_coerces_numeric_subscription_id_to_string() -> None:
    event = HotmartWebhookEvent.model_validate(
        {
            "request_id": "evt-num-1",
            "event": "PURCHASE_EXPIRED",
            "buyer": {"email": "numeric@example.com"},
            "subscription_id": 4148584,
        }
    )

    assert event.subscription_id == "4148584"
