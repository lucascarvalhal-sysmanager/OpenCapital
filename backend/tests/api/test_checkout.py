from __future__ import annotations

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client


class _DummyStripeService:
    def register_user(self, data):
        return {"uid": "uid-test", "email": data.email}

    def get_user_profile(self, email: str):
        return {"uid": "uid-test", "email": email, "name": "Test User"}

    def create_payment_intent(self, *, user_uid, product_slug, payment_method, installments, xpromo):
        return {
            "client_secret": "secret_test",
            "payment_intent_id": "pi_test",
            "amount_cents": 195000,
            "payment_method": payment_method,
            "order_id": "order-test",
        }

    def get_order(self, order_id: str):
        if order_id == "not-found":
            return None
        return {
            "order_id": order_id,
            "status": "pending",
            "amount_cents": 195000,
            "payment_method": "pix",
            "installments": 1,
        }


@pytest.fixture(autouse=True)
def _patch_service(monkeypatch: pytest.MonkeyPatch):
    from app.api.v1 import checkout_router

    monkeypatch.setattr(checkout_router, "get_stripe_service", lambda: _DummyStripeService())


def _valid_registration():
    return {
        "name": "Test User",
        "birth_date": "1990-01-15",
        "cpf": "12345678901",
        "phone": "11999999999",
        "email": "test@example.com",
        "password": "securepass123",
        "cep": "01001000",
        "street": "Rua Teste",
        "number": "123",
        "neighborhood": "Centro",
        "city": "São Paulo",
        "state": "SP",
        "accepts_terms": True,
        "accepts_notifications": True,
    }


def test_register_creates_user_and_returns_uid(client: TestClient) -> None:
    response = client.post("/api/v1/checkout/register", json=_valid_registration())
    assert response.status_code == 200
    assert response.json()["data"]["uid"] == "uid-test"
    assert "request_id" in response.json()["meta"]


def test_register_validates_required_fields(client: TestClient) -> None:
    response = client.post("/api/v1/checkout/register", json={"email": "x@y.com"})
    assert response.status_code == 422


def test_register_validates_cpf_format(client: TestClient) -> None:
    data = _valid_registration()
    data["cpf"] = "123"
    response = client.post("/api/v1/checkout/register", json=data)
    assert response.status_code == 422


def test_create_payment_intent_returns_client_secret(client: TestClient) -> None:
    response = client.post("/api/v1/checkout/create-payment-intent", json={
        "user_uid": "uid-1",
        "product_slug": "curso",
        "payment_method": "pix",
        "installments": 1,
    })
    assert response.status_code == 200
    assert response.json()["data"]["client_secret"] == "secret_test"


def test_create_payment_intent_validates_payment_method(client: TestClient) -> None:
    response = client.post("/api/v1/checkout/create-payment-intent", json={
        "user_uid": "uid-1",
        "product_slug": "curso",
        "payment_method": "bitcoin",
        "installments": 1,
    })
    assert response.status_code == 422


def test_get_order_returns_order_data(client: TestClient) -> None:
    response = client.get("/api/v1/checkout/order/order-123")
    assert response.status_code == 200
    assert response.json()["data"]["order_id"] == "order-123"


def test_get_order_not_found(client: TestClient) -> None:
    response = client.get("/api/v1/checkout/order/not-found")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"
