from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import require_role
from app.core.response import success_response
from app.core.security import UserContext
from app.services.education_service import EducationService

router = APIRouter(prefix="/api/v1/education", tags=["education"])
TRADER_USER_DEP = Depends(require_role("trader"))


def get_education_service() -> EducationService:
    return EducationService()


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
