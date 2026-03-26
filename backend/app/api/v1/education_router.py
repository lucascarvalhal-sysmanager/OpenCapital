from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import ACTIVE_SUBSCRIPTION_DEP, require_role
from app.core.exceptions import AppException
from app.core.response import success_response
from app.core.security import UserContext
from app.services.education_service import EducationService
from app.services.file_service import FileService

router = APIRouter(prefix="/api/v1/education", tags=["education"], dependencies=[ACTIVE_SUBSCRIPTION_DEP])
TRADER_USER_DEP = Depends(require_role("trader"))


def get_education_service() -> EducationService:
    return EducationService()


def get_file_service() -> FileService:
    return FileService()


@router.get("/live")
def get_live_classes(
    request: Request,
    week_start: str | None = Query(default=None),
    user: UserContext = TRADER_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_education_service().list_live_classes(uid=user.uid, week_start=week_start)
    return success_response(data, request_id=request_id)


@router.get("/videos")
def get_recorded_videos(
    request: Request,
    user: UserContext = TRADER_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_education_service().list_recorded_videos(uid=user.uid)
    return success_response(data, request_id=request_id)


@router.get("/library")
def get_library_materials(
    request: Request,
    user: UserContext = TRADER_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    raw_data = get_education_service().list_library_materials(uid=user.uid)

    materials = [
        {
            "id": item["id"],
            "title": item["title"],
            "description": item["description"],
            "category": item["category"],
            "file_type": item["file_type"],
            "file_size": item["file_size"],
            "trader_level": item["trader_level"],
            "is_available": item["is_available"],
        }
        for item in raw_data["materials"]
    ]

    return success_response(
        {
            "materials": materials,
            "updated_at": raw_data["updated_at"],
        },
        request_id=request_id,
    )


@router.post("/library/{material_id}/download-url")
def create_library_download_url(
    material_id: str,
    request: Request,
    user: UserContext = TRADER_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    education_service = get_education_service()
    material = education_service.get_library_material_by_id(uid=user.uid, material_id=material_id)

    if material is None or not material.get("file_path"):
        raise AppException(code="MATERIAL_NOT_FOUND", detail="Material indisponivel", status_code=404)

    signed_data = get_file_service().generate_signed_download_url(
        file_path=str(material["file_path"]),
        file_name=str(material.get("title") or "material"),
        expires_in_minutes=10,
    )

    return success_response(
        {
            "material_id": material["id"],
            "download_url": signed_data["download_url"],
            "expires_at": signed_data["expires_at"],
            "file_type": material["file_type"],
        },
        request_id=request_id,
    )
