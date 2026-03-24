from __future__ import annotations

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def auth_headers() -> dict[str, str]:
    return {
        "Authorization": "Bearer token",
        "Origin": "http://localhost:3000",
        "X-CSRF-Token": "csrf-token",
    }


def _patch_auth(monkeypatch: pytest.MonkeyPatch, *, role: str = "admin") -> None:
    from app.core import security

    def _fake_verify_id_token(_: str, check_revoked: bool = True) -> dict:
        assert check_revoked is True
        return {
            "uid": "uid-admin-1",
            "email": "admin@example.com",
            "role": role,
            "subscription": "active",
            "must_change_password": False,
        }

    monkeypatch.setattr(security, "get_firebase_app", lambda: None)
    monkeypatch.setattr(security.auth, "verify_id_token", _fake_verify_id_token)


_SAMPLE_PRODUCT = {
    "id": "prod-1",
    "name": "Plano Premium",
    "slug": "plano-premium",
    "description": "Acesso completo",
    "image_url": "",
    "price_cash_cents": 29900,
    "price_installment_total_cents": 35880,
    "installments": 12,
    "payment_methods": ["pix", "card"],
    "status": "active",
    "created_at": "2026-03-01T00:00:00+00:00",
    "updated_at": "2026-03-01T00:00:00+00:00",
    "created_by": "admin-1",
}


class _DummyAdminProductsService:
    def __init__(self) -> None:
        self._products = {"prod-1": dict(_SAMPLE_PRODUCT)}

    def list_products(self, page=1, page_size=20, status_filter=None):
        products = list(self._products.values())
        if status_filter:
            products = [p for p in products if p["status"] == status_filter]
        return {
            "products": products,
            "pagination": {"page": page, "page_size": page_size, "total": len(products), "total_pages": 1},
        }

    def get_product(self, product_id: str):
        from app.core.exceptions import AppException

        product = self._products.get(product_id)
        if not product:
            raise AppException(code="PRODUCT_NOT_FOUND", detail="Produto nao encontrado", status_code=404)
        return product

    def create_product(self, payload: dict, user_uid: str):
        new = {
            "id": "prod-new",
            "name": payload.get("name", ""),
            "slug": payload.get("slug", ""),
            "description": payload.get("description", ""),
            "image_url": payload.get("image_url", ""),
            "price_cash_cents": payload.get("price_cash_cents", 0),
            "price_installment_total_cents": payload.get("price_installment_total_cents", 0),
            "installments": payload.get("installments", 1),
            "payment_methods": payload.get("payment_methods", []),
            "status": payload.get("status", "active"),
            "created_at": "2026-03-01T00:00:00+00:00",
            "updated_at": "2026-03-01T00:00:00+00:00",
            "created_by": user_uid,
        }
        self._products["prod-new"] = new
        return new

    def update_product(self, product_id: str, payload: dict, user_uid: str):
        from app.core.exceptions import AppException

        if product_id not in self._products:
            raise AppException(code="PRODUCT_NOT_FOUND", detail="Produto nao encontrado", status_code=404)
        product = dict(self._products[product_id])
        product["name"] = payload.get("name", product["name"])
        self._products[product_id] = product
        return product

    def delete_product(self, product_id: str):
        from app.core.exceptions import AppException

        if product_id not in self._products:
            raise AppException(code="PRODUCT_NOT_FOUND", detail="Produto nao encontrado", status_code=404)
        del self._products[product_id]


def _patch_service(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.api.v1 import admin_products_router as module

    monkeypatch.setattr(module, "get_admin_products_service", lambda: _DummyAdminProductsService())


# ── Auth tests ──


def test_requires_authentication(client: TestClient) -> None:
    response = client.get("/api/v1/admin/products")
    assert response.status_code == 401


def test_rejects_non_admin(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    _patch_auth(monkeypatch, role="trader")
    response = client.get("/api/v1/admin/products", headers=auth_headers)
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


# ── CRUD tests ──


def test_list_products(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    _patch_auth(monkeypatch)
    _patch_service(monkeypatch)

    resp = client.get("/api/v1/admin/products", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert len(data["products"]) == 1
    assert data["products"][0]["name"] == "Plano Premium"
    assert "pagination" in data


def test_list_products_with_status_filter(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    _patch_auth(monkeypatch)
    _patch_service(monkeypatch)

    resp = client.get("/api/v1/admin/products?status=active", headers=auth_headers)
    assert resp.status_code == 200


def test_get_product(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    _patch_auth(monkeypatch)
    _patch_service(monkeypatch)

    resp = client.get("/api/v1/admin/products/prod-1", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["data"]["slug"] == "plano-premium"


def test_get_product_not_found(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    _patch_auth(monkeypatch)
    _patch_service(monkeypatch)

    resp = client.get("/api/v1/admin/products/nonexistent", headers=auth_headers)
    assert resp.status_code == 404


def test_create_product(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    _patch_auth(monkeypatch)
    _patch_service(monkeypatch)

    resp = client.post(
        "/api/v1/admin/products",
        headers=auth_headers,
        json={
            "name": "Plano Basic",
            "slug": "plano-basic",
            "description": "Acesso basico",
            "priceCashCents": 9900,
            "priceInstallmentTotalCents": 11880,
            "installments": 3,
            "paymentMethods": ["pix"],
        },
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["name"] == "Plano Basic"
    assert data["id"] == "prod-new"


def test_create_product_validation_error(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    _patch_auth(monkeypatch)
    _patch_service(monkeypatch)

    # Missing required fields
    resp = client.post(
        "/api/v1/admin/products",
        headers=auth_headers,
        json={"name": "X"},
    )
    assert resp.status_code == 422


def test_update_product(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    _patch_auth(monkeypatch)
    _patch_service(monkeypatch)

    resp = client.patch(
        "/api/v1/admin/products/prod-1",
        headers=auth_headers,
        json={
            "name": "Plano Gold",
            "slug": "plano-premium",
            "description": "Acesso completo",
            "priceCashCents": 29900,
            "priceInstallmentTotalCents": 35880,
            "installments": 12,
            "paymentMethods": ["pix", "card"],
        },
    )
    assert resp.status_code == 200
    assert resp.json()["data"]["name"] == "Plano Gold"


def test_delete_product(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    _patch_auth(monkeypatch)
    _patch_service(monkeypatch)

    resp = client.delete("/api/v1/admin/products/prod-1", headers=auth_headers)
    assert resp.status_code == 204


def test_delete_product_not_found(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    auth_headers: dict[str, str],
) -> None:
    _patch_auth(monkeypatch)
    _patch_service(monkeypatch)

    resp = client.delete("/api/v1/admin/products/nonexistent", headers=auth_headers)
    assert resp.status_code == 404
