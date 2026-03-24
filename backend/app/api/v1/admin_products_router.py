from __future__ import annotations

import base64
import binascii
from uuid import uuid4

from fastapi import APIRouter, Depends, Query, Request, Response

from app.api.deps import require_role
from app.core.exceptions import AppException
from app.core.firebase import get_storage_bucket
from app.core.response import success_response
from app.core.security import UserContext
from app.schemas.admin_products import ProductPayload
from app.services.admin_products_service import AdminProductsService
from app.services.file_service import FileService

router = APIRouter(prefix="/api/v1/admin/products", tags=["admin-products"])
ADMIN_USER_DEP = Depends(require_role("admin"))

ALLOWED_IMAGE_TYPES = {"image/png", "image/jpeg", "image/webp", "image/gif"}
MAX_IMAGE_SIZE = 5 * 1024 * 1024  # 5MB


def get_admin_products_service() -> AdminProductsService:
    return AdminProductsService()


def get_file_service() -> FileService:
    return FileService()


def _process_image_upload(payload: ProductPayload) -> str | None:
    """If image_base64 is provided, upload to Firebase Storage and return the public URL."""
    if not payload.image_base64 or not payload.image_file_name:
        return None

    try:
        file_bytes = base64.b64decode(payload.image_base64, validate=True)
    except (binascii.Error, ValueError):
        return None

    if len(file_bytes) > MAX_IMAGE_SIZE:
        raise AppException(
            code="FILE_TOO_LARGE",
            detail="Imagem excede limite de 5MB",
            status_code=422,
        )

    name = payload.image_file_name or "image.png"
    ext = name.rsplit(".", 1)[-1].strip().lower() if "." in name else "png"
    if ext not in {"png", "jpg", "jpeg", "webp", "gif"}:
        ext = "png"

    object_name = f"products/{uuid4().hex}.{ext}"
    bucket = get_storage_bucket()
    blob = bucket.blob(object_name)

    content_type = f"image/{ext}" if ext != "jpg" else "image/jpeg"
    blob.upload_from_string(file_bytes, content_type=content_type)

    bucket_name = bucket.name
    encoded_name = object_name.replace("/", "%2F")
    return f"https://firebasestorage.googleapis.com/v0/b/{bucket_name}/o/{encoded_name}?alt=media"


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

    image_url = _process_image_upload(payload)
    dump = payload.model_dump(exclude={"image_base64", "image_file_name"})
    if image_url:
        dump["image_url"] = image_url

    data = get_admin_products_service().create_product(payload=dump, user_uid=user.uid)
    return success_response(data, request_id=request_id)


@router.patch("/{product_id}")
def update_product(
    product_id: str,
    payload: ProductPayload,
    request: Request,
    user: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)

    image_url = _process_image_upload(payload)
    dump = payload.model_dump(exclude={"image_base64", "image_file_name"})
    if image_url:
        dump["image_url"] = image_url

    data = get_admin_products_service().update_product(
        product_id=product_id, payload=dump, user_uid=user.uid,
    )
    return success_response(data, request_id=request_id)


@router.delete("/{product_id}", status_code=204)
def delete_product(
    product_id: str,
    _: UserContext = ADMIN_USER_DEP,
):
    get_admin_products_service().delete_product(product_id=product_id)
    return Response(status_code=204)
