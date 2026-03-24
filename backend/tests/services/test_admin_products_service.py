from __future__ import annotations

import pytest

from app.core.exceptions import AppException
from app.services.admin_products_service import AdminProductsService


class _FakeSnapshot:
    def __init__(self, payload: dict, doc_id: str) -> None:
        self._payload = payload
        self.id = doc_id
        self.exists = True

    def to_dict(self) -> dict:
        return dict(self._payload)


class _FakeNotFoundSnapshot:
    def __init__(self) -> None:
        self.exists = False
        self.id = ""

    def to_dict(self) -> dict:
        return {}


class _FakeDocRef:
    def __init__(self, collection: _FakeCollection, doc_id: str) -> None:
        self._collection = collection
        self.id = doc_id

    def get(self):
        payload = self._collection._docs.get(self.id)
        if payload is None:
            return _FakeNotFoundSnapshot()
        return _FakeSnapshot(payload, self.id)

    def set(self, data: dict) -> None:
        self._collection._docs[self.id] = dict(data)

    def update(self, data: dict) -> None:
        current = self._collection._docs.get(self.id, {})
        current.update(data)
        self._collection._docs[self.id] = current

    def delete(self) -> None:
        self._collection._docs.pop(self.id, None)


def _extract_filter(field=None, op=None, value=None, *, filter=None):
    """Extract field/value from positional args or FieldFilter keyword."""
    if filter is not None:
        return getattr(filter, "field_path", ""), getattr(filter, "value", None)
    return field, value


class _FakeQuery:
    def __init__(self, docs: list[_FakeSnapshot]) -> None:
        self._docs = docs

    def limit(self, n: int):
        return _FakeQuery(self._docs[:n])

    def get(self):
        return self._docs

    def where(self, field=None, op=None, value=None, *, filter=None):
        f, v = _extract_filter(field, op, value, filter=filter)
        filtered = [d for d in self._docs if d.to_dict().get(f) == v]
        return _FakeQuery(filtered)


class _FakeCollection:
    _auto_id_counter = 0

    def __init__(self, docs: dict[str, dict]) -> None:
        self._docs = docs

    def stream(self):
        return [_FakeSnapshot(payload, doc_id) for doc_id, payload in self._docs.items()]

    def document(self, doc_id: str | None = None):
        if doc_id is None:
            _FakeCollection._auto_id_counter += 1
            doc_id = f"auto-id-{_FakeCollection._auto_id_counter}"
        return _FakeDocRef(self, doc_id)

    def where(self, field=None, op=None, value=None, *, filter=None):
        f, v = _extract_filter(field, op, value, filter=filter)
        snapshots = [_FakeSnapshot(p, did) for did, p in self._docs.items() if p.get(f) == v]
        return _FakeQuery(snapshots)


class _FakeDB:
    def __init__(self, products: dict[str, dict] | None = None) -> None:
        self._products = _FakeCollection(products or {})

    def collection(self, name: str):
        if name == "products":
            return self._products
        raise AssertionError(f"unexpected collection {name}")


_SAMPLE_PRODUCT = {
    "name": "Plano Premium",
    "slug": "plano-premium",
    "description": "Acesso completo a plataforma",
    "image_url": "https://img.example.com/premium.png",
    "price_cash_cents": 29900,
    "price_installment_total_cents": 35880,
    "installments": 12,
    "payment_methods": ["pix", "card"],
    "status": "active",
    "created_at": "2026-03-01T00:00:00+00:00",
    "updated_at": "2026-03-01T00:00:00+00:00",
    "created_by": "admin-1",
}


def _service(products: dict[str, dict] | None = None) -> AdminProductsService:
    return AdminProductsService(db_client=_FakeDB(products))


# ── list_products ──


def test_list_products_returns_all() -> None:
    svc = _service({"p1": dict(_SAMPLE_PRODUCT)})
    result = svc.list_products()
    assert len(result["products"]) == 1
    assert result["products"][0]["name"] == "Plano Premium"
    assert result["pagination"]["total"] == 1


def test_list_products_filter_by_status() -> None:
    products = {
        "p1": {**_SAMPLE_PRODUCT, "status": "active"},
        "p2": {**_SAMPLE_PRODUCT, "name": "Plano Basic", "slug": "plano-basic", "status": "inactive"},
    }
    svc = _service(products)

    result = svc.list_products(status_filter="active")
    assert len(result["products"]) == 1
    assert result["products"][0]["status"] == "active"

    result = svc.list_products(status_filter="inactive")
    assert len(result["products"]) == 1
    assert result["products"][0]["name"] == "Plano Basic"


def test_list_products_pagination() -> None:
    products = {f"p{i}": {**_SAMPLE_PRODUCT, "name": f"Product {i}", "slug": f"product-{i}"} for i in range(5)}
    svc = _service(products)

    result = svc.list_products(page=1, page_size=2)
    assert len(result["products"]) == 2
    assert result["pagination"]["total"] == 5
    assert result["pagination"]["total_pages"] == 3

    result = svc.list_products(page=3, page_size=2)
    assert len(result["products"]) == 1


def test_list_products_empty() -> None:
    svc = _service({})
    result = svc.list_products()
    assert result["products"] == []
    assert result["pagination"]["total"] == 0


# ── get_product ──


def test_get_product_found() -> None:
    svc = _service({"p1": dict(_SAMPLE_PRODUCT)})
    result = svc.get_product("p1")
    assert result["id"] == "p1"
    assert result["slug"] == "plano-premium"


def test_get_product_not_found() -> None:
    svc = _service({})
    with pytest.raises(AppException) as exc_info:
        svc.get_product("nonexistent")
    assert exc_info.value.status_code == 404


def test_get_product_empty_id() -> None:
    svc = _service({})
    with pytest.raises(AppException) as exc_info:
        svc.get_product("  ")
    assert exc_info.value.status_code == 404


# ── get_product_by_slug ──


def test_get_product_by_slug_active() -> None:
    svc = _service({"p1": dict(_SAMPLE_PRODUCT)})
    result = svc.get_product_by_slug("plano-premium")
    assert result["slug"] == "plano-premium"


def test_get_product_by_slug_inactive_not_found() -> None:
    product = {**_SAMPLE_PRODUCT, "status": "inactive"}
    svc = _service({"p1": product})
    with pytest.raises(AppException) as exc_info:
        svc.get_product_by_slug("plano-premium")
    assert exc_info.value.status_code == 404


def test_get_product_by_slug_empty() -> None:
    svc = _service({})
    with pytest.raises(AppException) as exc_info:
        svc.get_product_by_slug("")
    assert exc_info.value.status_code == 404


# ── create_product ──


def test_create_product_success() -> None:
    svc = _service({})
    payload = {
        "name": "Novo Produto",
        "slug": "novo-produto",
        "description": "Descricao do produto",
        "image_url": "https://img.example.com/new.png",
        "price_cash_cents": 19900,
        "price_installment_total_cents": 23880,
        "installments": 6,
        "payment_methods": ["pix"],
        "status": "active",
    }
    result = svc.create_product(payload, user_uid="admin-1")
    assert result["name"] == "Novo Produto"
    assert result["slug"] == "novo-produto"
    assert result["created_by"] == "admin-1"
    assert result["id"]


def test_create_product_missing_name() -> None:
    svc = _service({})
    with pytest.raises(AppException) as exc_info:
        svc.create_product({"slug": "x", "description": "d", "payment_methods": ["pix"]}, user_uid="a")
    assert exc_info.value.status_code == 422
    assert exc_info.value.field == "name"


def test_create_product_duplicate_slug() -> None:
    svc = _service({"p1": dict(_SAMPLE_PRODUCT)})
    payload = {**_SAMPLE_PRODUCT, "name": "Outro"}
    with pytest.raises(AppException) as exc_info:
        svc.create_product(payload, user_uid="admin-1")
    assert exc_info.value.status_code == 409
    assert exc_info.value.field == "slug"


def test_create_product_invalid_payment_method() -> None:
    svc = _service({})
    payload = {
        "name": "X",
        "slug": "x",
        "description": "d",
        "payment_methods": ["bitcoin"],
    }
    with pytest.raises(AppException) as exc_info:
        svc.create_product(payload, user_uid="a")
    assert exc_info.value.status_code == 422
    assert exc_info.value.field == "payment_methods"


def test_create_product_empty_payment_methods() -> None:
    svc = _service({})
    payload = {
        "name": "X",
        "slug": "x",
        "description": "d",
        "payment_methods": [],
    }
    with pytest.raises(AppException) as exc_info:
        svc.create_product(payload, user_uid="a")
    assert exc_info.value.status_code == 422


# ── update_product ──


def test_update_product_success() -> None:
    svc = _service({"p1": dict(_SAMPLE_PRODUCT)})
    result = svc.update_product("p1", {"name": "Plano Gold"}, user_uid="admin-2")
    assert result["name"] == "Plano Gold"
    assert result["slug"] == "plano-premium"  # unchanged


def test_update_product_slug_unique_excludes_self() -> None:
    svc = _service({"p1": dict(_SAMPLE_PRODUCT)})
    # Same slug as self — should NOT raise
    result = svc.update_product("p1", {"slug": "plano-premium"}, user_uid="admin-1")
    assert result["slug"] == "plano-premium"


def test_update_product_slug_duplicate_different_doc() -> None:
    products = {
        "p1": dict(_SAMPLE_PRODUCT),
        "p2": {**_SAMPLE_PRODUCT, "name": "Outro", "slug": "outro-plano"},
    }
    svc = _service(products)
    with pytest.raises(AppException) as exc_info:
        svc.update_product("p2", {"slug": "plano-premium"}, user_uid="admin-1")
    assert exc_info.value.status_code == 409


def test_update_product_not_found() -> None:
    svc = _service({})
    with pytest.raises(AppException) as exc_info:
        svc.update_product("nonexistent", {"name": "X"}, user_uid="a")
    assert exc_info.value.status_code == 404


# ── delete_product ──


def test_delete_product_success() -> None:
    svc = _service({"p1": dict(_SAMPLE_PRODUCT)})
    svc.delete_product("p1")
    # Verify deleted
    with pytest.raises(AppException) as exc_info:
        svc.get_product("p1")
    assert exc_info.value.status_code == 404


def test_delete_product_not_found() -> None:
    svc = _service({})
    with pytest.raises(AppException) as exc_info:
        svc.delete_product("nonexistent")
    assert exc_info.value.status_code == 404
