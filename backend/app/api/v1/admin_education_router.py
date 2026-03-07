from __future__ import annotations

import base64
import binascii
from typing import Any

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from app.api.deps import require_role
from app.core.exceptions import AppException
from app.core.response import success_response
from app.core.security import UserContext
from app.services.education_service import EducationService
from app.services.file_service import FileService

router = APIRouter(prefix="/api/v1/admin/education", tags=["admin-education"])
ADMIN_USER_DEP = Depends(require_role("admin"))


class AdminLiveClassPayload(BaseModel):
    title: str
    professor: str
    category: str
    zoom_link: str
    scheduled_at: str
    duration_minutes: int
    trader_level: str
    is_active: bool = True


class AdminVideoPayload(BaseModel):
    title: str
    description: str
    category: str
    subject: str
    panda_video_id: str
    trader_level: str
    thumbnail_url: str = ""
    is_active: bool = True


class AdminMaterialPayload(BaseModel):
    title: str
    description: str
    category: str
    trader_level: str
    is_active: bool = True
    file_name: str | None = None
    file_content_base64: str | None = None
    file_content_type: str | None = None


def get_education_service() -> EducationService:
    return EducationService()


def get_file_service() -> FileService:
    return FileService()


@router.get("/live")
def list_admin_live_classes(
    request: Request,
    _: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_education_service().list_admin_live_classes()
    return success_response(data, request_id=request_id)


@router.post("/live")
def create_admin_live_class(
    payload: AdminLiveClassPayload,
    request: Request,
    user: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_education_service().create_admin_live_class(payload=payload.model_dump(), user_uid=user.uid)
    return success_response(data, request_id=request_id)


@router.put("/live/{class_id}")
def update_admin_live_class(
    class_id: str,
    payload: AdminLiveClassPayload,
    request: Request,
    user: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_education_service().update_admin_live_class(
        class_id=class_id,
        payload=payload.model_dump(),
        user_uid=user.uid,
    )
    return success_response(data, request_id=request_id)


@router.delete("/live/{class_id}")
def delete_admin_live_class(
    class_id: str,
    request: Request,
    _: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    get_education_service().delete_admin_live_class(class_id=class_id)
    return success_response({"deleted": True, "id": class_id}, request_id=request_id)


@router.get("/videos")
def list_admin_videos(
    request: Request,
    _: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_education_service().list_admin_videos()
    return success_response(data, request_id=request_id)


@router.post("/videos")
def create_admin_video(
    payload: AdminVideoPayload,
    request: Request,
    user: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_education_service().create_admin_video(payload=payload.model_dump(), user_uid=user.uid)
    return success_response(data, request_id=request_id)


@router.put("/videos/{video_id}")
def update_admin_video(
    video_id: str,
    payload: AdminVideoPayload,
    request: Request,
    user: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_education_service().update_admin_video(
        video_id=video_id,
        payload=payload.model_dump(),
        user_uid=user.uid,
    )
    return success_response(data, request_id=request_id)


@router.delete("/videos/{video_id}")
def delete_admin_video(
    video_id: str,
    request: Request,
    _: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    get_education_service().delete_admin_video(video_id=video_id)
    return success_response({"deleted": True, "id": video_id}, request_id=request_id)


@router.get("/materials")
def list_admin_materials(
    request: Request,
    _: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_education_service().list_admin_materials()
    return success_response(data, request_id=request_id)


@router.post("/materials")
def create_admin_material(
    payload: AdminMaterialPayload,
    request: Request,
    user: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    if not payload.file_content_base64 or not payload.file_name:
        raise AppException(
            code="VALIDATION_ERROR",
            detail="Arquivo obrigatorio para criar material",
            status_code=422,
            field="file_content_base64",
        )

    try:
        file_bytes = base64.b64decode(payload.file_content_base64, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise AppException(
            code="VALIDATION_ERROR",
            detail="Arquivo em base64 invalido",
            status_code=422,
            field="file_content_base64",
        ) from exc

    upload_data = get_file_service().upload_material_file(
        file_bytes=file_bytes,
        file_name=payload.file_name,
        content_type=payload.file_content_type,
    )
    payload_data: dict[str, Any] = {
        "title": payload.title,
        "description": payload.description,
        "category": payload.category,
        "trader_level": payload.trader_level,
        "is_active": payload.is_active,
    }
    data = get_education_service().create_admin_material(
        payload=payload_data,
        upload_data=upload_data,
        user_uid=user.uid,
    )
    return success_response(data, request_id=request_id)


@router.put("/materials/{material_id}")
def update_admin_material(
    material_id: str,
    payload: AdminMaterialPayload,
    request: Request,
    user: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    upload_data = None
    if payload.file_content_base64 and payload.file_name:
        try:
            file_bytes = base64.b64decode(payload.file_content_base64, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise AppException(
                code="VALIDATION_ERROR",
                detail="Arquivo em base64 invalido",
                status_code=422,
                field="file_content_base64",
            ) from exc
        upload_data = get_file_service().upload_material_file(
            file_bytes=file_bytes,
            file_name=payload.file_name,
            content_type=payload.file_content_type,
        )

    payload_data: dict[str, Any] = {
        "title": payload.title,
        "description": payload.description,
        "category": payload.category,
        "trader_level": payload.trader_level,
        "is_active": payload.is_active,
    }
    data = get_education_service().update_admin_material(
        material_id=material_id,
        payload=payload_data,
        upload_data=upload_data,
        user_uid=user.uid,
    )
    return success_response(data, request_id=request_id)


@router.delete("/materials/{material_id}")
def delete_admin_material(
    material_id: str,
    request: Request,
    _: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    material = get_education_service().delete_admin_material(material_id=material_id)
    storage_path = str(material.get("storage_path") or material.get("file_path") or "").strip()
    if storage_path:
        get_file_service().delete_file(file_path=storage_path)
    return success_response({"deleted": True, "id": material_id}, request_id=request_id)
