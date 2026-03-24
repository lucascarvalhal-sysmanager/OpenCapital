from __future__ import annotations

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client


_ACTIVE_PRODUCT = {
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

_INACTIVE_PRODUCT = {
    **_ACTIVE_PRODUCT,
    "id": "prod-2",
    "name": "Plano Legacy",
    "slug": "plano-legacy",
    "status": "inactive",
}


class _DummyProductsService:
    def list_products(self, page=1, page_size=20, status_filter=None):
        products = [_ACTIVE_PRODUCT, _INACTIVE_PRODUCT]
        if status_filter:
            products = [p for p in products if p["status"] == status_filter]
        return {
            "products": products,
            "pagination": {"page": page, "page_size": page_size, "total": len(products), "total_pages": 1},
        }

    def get_product_by_slug(self, slug: str):
        from app.core.exceptions import AppException

        if slug == "plano-premium":
            return _ACTIVE_PRODUCT
        raise AppException(code="PRODUCT_NOT_FOUND", detail="Produto nao encontrado", status_code=404)


def _patch_service(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.api.v1 import checkout_products_router as module

    monkeypatch.setattr(module, "get_products_service", lambda: _DummyProductsService())


# ── Public access (no auth required) ──


def test_list_active_products_no_auth_required(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_service(monkeypatch)

    resp = client.get("/api/v1/checkout/products")
    assert resp.status_code == 200
    data = resp.json()["data"]
    # Should only return active products (filtered by status_filter="active")
    assert len(data["products"]) == 1
    assert data["products"][0]["status"] == "active"


def test_get_product_by_slug_active(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_service(monkeypatch)

    resp = client.get("/api/v1/checkout/products/plano-premium")
    assert resp.status_code == 200
    assert resp.json()["data"]["slug"] == "plano-premium"


def test_get_product_by_slug_not_found(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_service(monkeypatch)

    resp = client.get("/api/v1/checkout/products/nonexistent-slug")
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "PRODUCT_NOT_FOUND"


def test_get_inactive_product_by_slug_returns_404(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_service(monkeypatch)

    resp = client.get("/api/v1/checkout/products/plano-legacy")
    assert resp.status_code == 404
