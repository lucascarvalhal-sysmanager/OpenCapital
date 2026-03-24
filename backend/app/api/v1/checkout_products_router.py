from __future__ import annotations

from fastapi import APIRouter, Request

from app.core.response import success_response
from app.services.admin_products_service import AdminProductsService

router = APIRouter(prefix="/api/v1/checkout/products", tags=["checkout-products"])


def get_products_service() -> AdminProductsService:
    return AdminProductsService()


@router.get("")
def list_active_products(request: Request):
    request_id = getattr(request.state, "request_id", None)
    data = get_products_service().list_products(status_filter="active")
    return success_response(data, request_id=request_id)


@router.get("/{slug}")
def get_product_by_slug(slug: str, request: Request):
    request_id = getattr(request.state, "request_id", None)
    data = get_products_service().get_product_by_slug(slug=slug)
    return success_response(data, request_id=request_id)
