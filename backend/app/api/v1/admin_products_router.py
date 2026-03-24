from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request, Response

from app.api.deps import require_role
from app.core.response import success_response
from app.core.security import UserContext
from app.schemas.admin_products import ProductPayload
from app.services.admin_products_service import AdminProductsService

router = APIRouter(prefix="/api/v1/admin/products", tags=["admin-products"])
ADMIN_USER_DEP = Depends(require_role("admin"))


def get_admin_products_service() -> AdminProductsService:
    return AdminProductsService()


@router.get("")
def list_products(
    request: Request,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status: str | None = Query(default=None),
    _: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_admin_products_service().list_products(
        page=page, page_size=page_size, status_filter=status,
    )
    return success_response(data, request_id=request_id)


@router.get("/{product_id}")
def get_product(
    product_id: str,
    request: Request,
    _: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_admin_products_service().get_product(product_id=product_id)
    return success_response(data, request_id=request_id)


@router.post("")
def create_product(
    payload: ProductPayload,
    request: Request,
    user: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_admin_products_service().create_product(
        payload=payload.model_dump(), user_uid=user.uid,
    )
    return success_response(data, request_id=request_id)


@router.patch("/{product_id}")
def update_product(
    product_id: str,
    payload: ProductPayload,
    request: Request,
    user: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_admin_products_service().update_product(
        product_id=product_id, payload=payload.model_dump(), user_uid=user.uid,
    )
    return success_response(data, request_id=request_id)


@router.delete("/{product_id}", status_code=204)
def delete_product(
    product_id: str,
    _: UserContext = ADMIN_USER_DEP,
):
    get_admin_products_service().delete_product(product_id=product_id)
    return Response(status_code=204)
