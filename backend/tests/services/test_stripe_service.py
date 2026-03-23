from __future__ import annotations

from types import SimpleNamespace

import pytest

from app.schemas.checkout import CheckoutUserRegistration
from app.services.stripe_service import StripePaymentService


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
        if email in self.by_email:
            raise ValueError("email already exists")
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
    def __init__(self, exists: bool, data: dict | None = None):
        self.exists = exists
        self._data = data

    def to_dict(self):
        return self._data or {}


class FakeDoc:
    def __init__(self, path: str, store: dict[str, dict]):
        self.path = path
        self.id = path.split("/")[-1]
        self.store = store

    def get(self):
        data = self.store.get(self.path)
        return FakeSnapshot(data is not None, data)

    def create(self, payload: dict):
        if self.path in self.store:
            raise RuntimeError("AlreadyExists")
        self.store[self.path] = dict(payload)

    def set(self, payload: dict, merge: bool = False):
        current = self.store.get(self.path, {})
        self.store[self.path] = {**current, **payload} if merge else dict(payload)

    def update(self, payload: dict):
        current = self.store.get(self.path, {})
        self.store[self.path] = {**current, **payload}


class FakeQuery:
    def __init__(self, docs: list[FakeDoc]):
        self._docs = docs

    def limit(self, _n: int):
        return self

    def get(self):
        return self._docs


class FakeCollection:
    def __init__(self, prefix: str, store: dict[str, dict]):
        self.prefix = prefix
        self.store = store

    def document(self, doc_id: str):
        return FakeDoc(f"{self.prefix}/{doc_id}", self.store)

    def where(self, field: str, op: str, value):
        results = []
        for key, data in self.store.items():
            if key.startswith(self.prefix + "/") and data.get(field) == value:
                doc = FakeDoc(key, self.store)
                doc.exists = True
                doc._data = data

                class _Snap:
                    def __init__(self, d, k):
                        self.id = k.split("/")[-1]
                        self.exists = True
                        self._data = d

                    def to_dict(self):
                        return self._data

                results.append(_Snap(data, key))
        return FakeQuery(results)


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


def _make_registration(**overrides) -> CheckoutUserRegistration:
    defaults = {
        "name": "Test User",
        "birth_date": "1990-01-15",
        "cpf": "12345678901",
        "phone": "11999999999",
        "email": "test@example.com",
        "password": "securepass123",
        "cep": "01001000",
        "street": "Rua Teste",
        "number": "123",
        "complement": None,
        "neighborhood": "Centro",
        "city": "São Paulo",
        "state": "SP",
        "accepts_terms": True,
        "accepts_notifications": True,
    }
    defaults.update(overrides)
    return CheckoutUserRegistration(**defaults)


def _make_service(auth_client=None, db=None, email_sender=None) -> tuple[StripePaymentService, FakeAuthClient, FakeDB, FakeEmailSender]:
    ac = auth_client or FakeAuthClient()
    d = db or FakeDB()
    es = email_sender or FakeEmailSender()
    svc = StripePaymentService(auth_client=ac, db_client=d, email_sender=es)
    return svc, ac, d, es


def test_register_user_creates_firebase_user_with_pending_subscription() -> None:
    service, auth_client, db, _ = _make_service()
    data = _make_registration()

    result = service.register_user(data)

    assert result["uid"] == "uid-1"
    assert result["email"] == "test@example.com"
    assert auth_client.created_users == ["test@example.com"]
    _, claims = auth_client.claims_updates[-1]
    assert claims["role"] == "trader"
    assert claims["subscription"] == "pending"
    # Check Firestore user data
    user_data = db.store["users/uid-1"]
    assert user_data["cpf"] == "12345678901"
    assert user_data["address"]["city"] == "São Paulo"


def test_register_user_fails_if_email_exists() -> None:
    service, _, _, _ = _make_service()
    data = _make_registration()
    service.register_user(data)

    with pytest.raises(ValueError, match="email already exists"):
        service.register_user(data)


def test_create_payment_intent_creates_order_in_firestore(monkeypatch: pytest.MonkeyPatch) -> None:
    import stripe

    monkeypatch.setattr(
        stripe.PaymentIntent,
        "create",
        lambda **kwargs: SimpleNamespace(id="pi_test_123", client_secret="secret_test_123"),
    )
    service, auth_client, db, _ = _make_service()
    # Register user first
    reg_data = _make_registration()
    reg_result = service.register_user(reg_data)
    uid = reg_result["uid"]

    result = service.create_payment_intent(
        user_uid=uid, product_slug="curso-anual", payment_method="pix", installments=1, xpromo="AFF123",
    )

    assert result["client_secret"] == "secret_test_123"
    assert result["payment_intent_id"] == "pi_test_123"
    assert result["amount_cents"] == 195000
    # Verify order in Firestore
    order_id = result["order_id"]
    order_data = db.store[f"orders/{order_id}"]
    assert order_data["status"] == "pending"
    assert order_data["xpromo"] == "AFF123"
    assert order_data["stripe_payment_intent_id"] == "pi_test_123"


def test_create_payment_intent_pix_uses_correct_amount(monkeypatch: pytest.MonkeyPatch) -> None:
    import stripe

    captured = {}

    def _capture_create(**kwargs):
        captured.update(kwargs)
        return SimpleNamespace(id="pi_pix", client_secret="sec_pix")

    monkeypatch.setattr(stripe.PaymentIntent, "create", _capture_create)
    service, auth_client, _, _ = _make_service()
    reg = service.register_user(_make_registration())

    result = service.create_payment_intent(
        user_uid=reg["uid"], product_slug="curso", payment_method="pix", installments=1, xpromo=None,
    )

    assert result["amount_cents"] == 195000
    assert captured["amount"] == 195000
    assert captured["payment_method_types"] == ["pix"]


def test_create_payment_intent_card_12x_uses_correct_amount(monkeypatch: pytest.MonkeyPatch) -> None:
    import stripe

    captured = {}

    def _capture_create(**kwargs):
        captured.update(kwargs)
        return SimpleNamespace(id="pi_card", client_secret="sec_card")

    monkeypatch.setattr(stripe.PaymentIntent, "create", _capture_create)
    service, auth_client, _, _ = _make_service()
    reg = service.register_user(_make_registration())

    result = service.create_payment_intent(
        user_uid=reg["uid"], product_slug="curso", payment_method="card", installments=12, xpromo=None,
    )

    assert result["amount_cents"] == 234000
    assert captured["amount"] == 234000
    assert captured["payment_method_types"] == ["card"]


def test_webhook_payment_succeeded_activates_subscription() -> None:
    service, auth_client, db, email_sender = _make_service()

    # Create user and order
    reg = service.register_user(_make_registration())
    uid = reg["uid"]
    order_id = "order-001"
    db.store[f"orders/{order_id}"] = {
        "order_id": order_id,
        "user_uid": uid,
        "user_email": "test@example.com",
        "status": "pending",
        "stripe_payment_intent_id": "pi_success",
        "amount_cents": 195000,
        "payment_method": "pix",
        "installments": 1,
    }

    event = SimpleNamespace(
        id="evt_success_1",
        type="payment_intent.succeeded",
        data=SimpleNamespace(
            object=SimpleNamespace(id="pi_success", metadata={"user_uid": uid}),
        ),
    )

    result = service.process_webhook_event(event, request_id="req-1")

    assert result["duplicate"] is False
    assert result["status"] == "processed"
    # Check claims updated to active
    _, claims = auth_client.claims_updates[-1]
    assert claims["subscription"] == "active"
    assert "subscription_expires_at" in claims
    # Check order status updated
    assert db.store[f"orders/{order_id}"]["status"] == "paid"


def test_webhook_payment_succeeded_sends_welcome_email() -> None:
    service, auth_client, db, email_sender = _make_service()

    reg = service.register_user(_make_registration())
    uid = reg["uid"]
    db.store["orders/ord-email"] = {
        "order_id": "ord-email",
        "user_uid": uid,
        "user_email": "test@example.com",
        "status": "pending",
        "stripe_payment_intent_id": "pi_email",
        "amount_cents": 195000,
        "payment_method": "card",
        "installments": 1,
    }

    event = SimpleNamespace(
        id="evt_email_1",
        type="payment_intent.succeeded",
        data=SimpleNamespace(
            object=SimpleNamespace(id="pi_email", metadata={"user_uid": uid}),
        ),
    )

    service.process_webhook_event(event, request_id="req-email")

    assert len(email_sender.calls) == 1
    assert email_sender.calls[0][0] == "test@example.com"


def test_webhook_payment_succeeded_is_idempotent() -> None:
    service, auth_client, db, _ = _make_service()

    reg = service.register_user(_make_registration())
    uid = reg["uid"]
    db.store["orders/ord-idem"] = {
        "order_id": "ord-idem",
        "user_uid": uid,
        "status": "pending",
        "stripe_payment_intent_id": "pi_idem",
        "amount_cents": 195000,
        "payment_method": "pix",
        "installments": 1,
    }

    event = SimpleNamespace(
        id="evt_idem_1",
        type="payment_intent.succeeded",
        data=SimpleNamespace(
            object=SimpleNamespace(id="pi_idem", metadata={"user_uid": uid}),
        ),
    )

    first = service.process_webhook_event(event, request_id="req-1")
    second = service.process_webhook_event(event, request_id="req-2")

    assert first["duplicate"] is False
    assert second["duplicate"] is True


def test_webhook_payment_failed_updates_order_status() -> None:
    service, _, db, _ = _make_service()

    db.store["orders/ord-fail"] = {
        "order_id": "ord-fail",
        "user_uid": "uid-x",
        "status": "pending",
        "stripe_payment_intent_id": "pi_fail",
        "amount_cents": 195000,
        "payment_method": "card",
        "installments": 1,
    }

    event = SimpleNamespace(
        id="evt_fail_1",
        type="payment_intent.payment_failed",
        data=SimpleNamespace(
            object=SimpleNamespace(id="pi_fail", metadata={}),
        ),
    )

    result = service.process_webhook_event(event, request_id="req-fail")

    assert result["status"] == "processed"
    assert db.store["orders/ord-fail"]["status"] == "failed"


def test_webhook_charge_refunded_cancels_subscription() -> None:
    service, auth_client, db, _ = _make_service()

    reg = service.register_user(_make_registration())
    uid = reg["uid"]
    db.store["orders/ord-refund"] = {
        "order_id": "ord-refund",
        "user_uid": uid,
        "status": "paid",
        "stripe_payment_intent_id": "pi_refund",
        "amount_cents": 195000,
        "payment_method": "card",
        "installments": 1,
    }

    event = SimpleNamespace(
        id="evt_refund_1",
        type="charge.refunded",
        data=SimpleNamespace(
            object=SimpleNamespace(id="ch_refund", payment_intent="pi_refund"),
        ),
    )

    result = service.process_webhook_event(event, request_id="req-refund")

    assert result["status"] == "processed"
    assert db.store["orders/ord-refund"]["status"] == "refunded"
    _, claims = auth_client.claims_updates[-1]
    assert claims["subscription"] == "cancelled"
