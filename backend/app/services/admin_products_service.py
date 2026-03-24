from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from firebase_admin import firestore

from app.core.exceptions import AppException
from app.core.firebase import get_firebase_app

ALLOWED_PAYMENT_METHODS = {"pix", "card"}
COLLECTION = "products"


class AdminProductsService:
    def __init__(self, db_client=None) -> None:
        self.db = db_client or firestore.client(app=get_firebase_app())

    @staticmethod
    def _now_iso() -> str:
        return datetime.now(UTC).isoformat()

    @staticmethod
    def _normalize_text(value: Any) -> str:
        return str(value or "").strip()

    @staticmethod
    def _require_non_empty(value: Any, *, field: str, message: str) -> str:
        normalized = str(value or "").strip()
        if not normalized:
            raise AppException(
                code="VALIDATION_ERROR",
                detail=message,
                status_code=422,
                field=field,
            )
        return normalized

    def _get_doc_or_404(self, doc_id: str):
        normalized_id = doc_id.strip()
        if not normalized_id:
            raise AppException(code="PRODUCT_NOT_FOUND", detail="Produto nao encontrado", status_code=404)

        doc_ref = self.db.collection(COLLECTION).document(normalized_id)
        snapshot = doc_ref.get()
        if not getattr(snapshot, "exists", False):
            raise AppException(code="PRODUCT_NOT_FOUND", detail="Produto nao encontrado", status_code=404)
        return doc_ref, snapshot

    def _check_slug_unique(self, slug: str, *, exclude_id: str | None = None) -> None:
        from google.cloud.firestore_v1.base_query import FieldFilter

        query = self.db.collection(COLLECTION).where(filter=FieldFilter("slug", "==", slug)).limit(2).get()
        for doc in query:
            if exclude_id and doc.id == exclude_id:
                continue
            raise AppException(
                code="SLUG_DUPLICATE",
                detail=f"Slug '{slug}' ja esta em uso",
                status_code=409,
                field="slug",
            )

    @staticmethod
    def _validate_payment_methods(methods: list[str]) -> list[str]:
        if not methods:
            raise AppException(
                code="VALIDATION_ERROR",
                detail="Pelo menos uma forma de pagamento e obrigatoria",
                status_code=422,
                field="payment_methods",
            )
        invalid = set(methods) - ALLOWED_PAYMENT_METHODS
        if invalid:
            raise AppException(
                code="VALIDATION_ERROR",
                detail=f"Formas de pagamento invalidas: {', '.join(sorted(invalid))}. Permitidas: pix, card",
                status_code=422,
                field="payment_methods",
            )
        return methods

    @staticmethod
    def _to_response(doc_id: str, data: dict[str, Any]) -> dict[str, Any]:
        return {
            "id": doc_id,
            "name": data.get("name", ""),
            "slug": data.get("slug", ""),
            "description": data.get("description", ""),
            "image_url": data.get("image_url", ""),
            "price_cash_cents": data.get("price_cash_cents", 0),
            "price_installment_total_cents": data.get("price_installment_total_cents", 0),
            "installments": data.get("installments", 1),
            "payment_methods": data.get("payment_methods", []),
            "status": data.get("status", "inactive"),
            "created_at": data.get("created_at", ""),
            "updated_at": data.get("updated_at", ""),
            "created_by": data.get("created_by", ""),
        }

    def list_products(
        self,
        page: int = 1,
        page_size: int = 20,
        status_filter: str | None = None,
    ) -> dict[str, Any]:
        docs: list[dict[str, Any]] = []
        for snapshot in self.db.collection(COLLECTION).stream():
            data = snapshot.to_dict() or {}
            data["id"] = snapshot.id
            docs.append(data)

        # Filter by status
        if status_filter:
            docs = [d for d in docs if d.get("status") == status_filter]

        # Sort by updated_at DESC
        docs.sort(key=lambda d: str(d.get("updated_at") or d.get("created_at") or ""), reverse=True)

        # Paginate
        total = len(docs)
        start = (page - 1) * page_size
        end = start + page_size
        page_docs = docs[start:end]

        return {
            "products": [self._to_response(d["id"], d) for d in page_docs],
            "pagination": {
                "page": page,
                "page_size": page_size,
                "total": total,
                "total_pages": (total + page_size - 1) // page_size if page_size > 0 else 0,
            },
        }

    def get_product(self, product_id: str) -> dict[str, Any]:
        doc_ref, snapshot = self._get_doc_or_404(product_id)
        data = snapshot.to_dict() or {}
        return self._to_response(doc_ref.id, data)

    def get_product_by_slug(self, slug: str) -> dict[str, Any]:
        normalized = slug.strip()
        if not normalized:
            raise AppException(code="PRODUCT_NOT_FOUND", detail="Produto nao encontrado", status_code=404)

        from google.cloud.firestore_v1.base_query import FieldFilter

        query = (
            self.db.collection(COLLECTION)
            .where(filter=FieldFilter("slug", "==", normalized))
            .where(filter=FieldFilter("status", "==", "active"))
            .limit(1)
            .get()
        )
        results = list(query)
        if not results:
            raise AppException(code="PRODUCT_NOT_FOUND", detail="Produto nao encontrado", status_code=404)

        doc = results[0]
        data = doc.to_dict() or {}
        return self._to_response(doc.id, data)

    def create_product(self, payload: dict[str, Any], user_uid: str) -> dict[str, Any]:
        name = self._require_non_empty(payload.get("name"), field="name", message="Nome e obrigatorio")
        slug = self._require_non_empty(payload.get("slug"), field="slug", message="Slug e obrigatorio")
        description = self._require_non_empty(
            payload.get("description"), field="description", message="Descricao e obrigatoria"
        )
        image_url = self._normalize_text(payload.get("image_url"))
        price_cash_cents = payload.get("price_cash_cents", 0)
        price_installment_total_cents = payload.get("price_installment_total_cents", 0)
        installments = payload.get("installments", 1)
        payment_methods = self._validate_payment_methods(payload.get("payment_methods", []))
        status = payload.get("status", "active")

        self._check_slug_unique(slug)
        now_iso = self._now_iso()

        doc_ref = self.db.collection(COLLECTION).document()
        data = {
            "id": doc_ref.id,
            "name": name,
            "slug": slug,
            "description": description,
            "image_url": image_url,
            "price_cash_cents": price_cash_cents,
            "price_installment_total_cents": price_installment_total_cents,
            "installments": installments,
            "payment_methods": payment_methods,
            "status": status,
            "created_at": now_iso,
            "updated_at": now_iso,
            "created_by": user_uid,
        }
        doc_ref.set(data)
        return self._to_response(doc_ref.id, data)

    def update_product(self, product_id: str, payload: dict[str, Any], user_uid: str) -> dict[str, Any]:
        doc_ref, snapshot = self._get_doc_or_404(product_id)
        current = snapshot.to_dict() or {}

        name = self._require_non_empty(
            payload.get("name", current.get("name")), field="name", message="Nome e obrigatorio"
        )
        slug = self._require_non_empty(
            payload.get("slug", current.get("slug")), field="slug", message="Slug e obrigatorio"
        )
        description = self._require_non_empty(
            payload.get("description", current.get("description")),
            field="description",
            message="Descricao e obrigatoria",
        )
        image_url = self._normalize_text(payload.get("image_url", current.get("image_url")))
        price_cash_cents = payload.get("price_cash_cents", current.get("price_cash_cents", 0))
        price_installment_total_cents = payload.get(
            "price_installment_total_cents", current.get("price_installment_total_cents", 0)
        )
        installments = payload.get("installments", current.get("installments", 1))
        payment_methods = self._validate_payment_methods(
            payload.get("payment_methods", current.get("payment_methods", []))
        )
        status = payload.get("status", current.get("status", "active"))

        self._check_slug_unique(slug, exclude_id=product_id)

        update_data = {
            "name": name,
            "slug": slug,
            "description": description,
            "image_url": image_url,
            "price_cash_cents": price_cash_cents,
            "price_installment_total_cents": price_installment_total_cents,
            "installments": installments,
            "payment_methods": payment_methods,
            "status": status,
            "updated_at": self._now_iso(),
        }
        doc_ref.update(update_data)

        merged = {**current, **update_data, "id": product_id}
        return self._to_response(product_id, merged)

    def delete_product(self, product_id: str) -> None:
        doc_ref, _ = self._get_doc_or_404(product_id)
        doc_ref.delete()
