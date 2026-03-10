from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.api.deps import require_role
from app.core.exceptions import AppException
from app.core.response import success_response
from app.core.security import UserContext
from app.schemas.gamification import MissionCreatePayload, MissionUpdatePayload, RankConfigUpdatePayload
from app.services.gamification_service import GamificationService

router = APIRouter(prefix="/api/v1/admin/gamification", tags=["admin-gamification"])
ADMIN_USER_DEP = Depends(require_role("admin"))


def get_gamification_service() -> GamificationService:
    return GamificationService()


@router.get("/rank-config")
def get_rank_config(
    request: Request,
    user: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    service = get_gamification_service()
    config = service._load_rank_config()
    from app.services.gamification_service import DEFAULT_RANK_THRESHOLDS

    ref = service.db.collection("gamification_config").document("ranks")
    doc = ref.get()
    doc_data = doc.to_dict() or {} if doc.exists else {}

    data = {
        "thresholds": config or DEFAULT_RANK_THRESHOLDS,
        "updated_at": _format_ts(doc_data.get("updated_at")),
        "updated_by": doc_data.get("updated_by"),
    }
    return success_response(data, request_id=request_id)


@router.put("/rank-config")
def update_rank_config(
    payload: RankConfigUpdatePayload,
    request: Request,
    user: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    service = get_gamification_service()

    # Validate all thresholds are non-negative
    for name, threshold in payload.thresholds.items():
        if threshold < 0:
            raise AppException(
                code="VALIDATION_ERROR",
                detail=f"Threshold for '{name}' must be non-negative",
                status_code=400,
                field="thresholds",
            )

    from firebase_admin import firestore as fs

    ref = service.db.collection("gamification_config").document("ranks")
    ref.set({
        "thresholds": payload.thresholds,
        "updated_at": fs.SERVER_TIMESTAMP,
        "updated_by": user.uid,
    })

    data = {
        "thresholds": payload.thresholds,
        "updated_by": user.uid,
    }
    return success_response(data, request_id=request_id)


@router.get("/missions")
def list_missions(
    request: Request,
    user: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_gamification_service().list_all_missions()
    return success_response(data, request_id=request_id)


@router.post("/missions")
def create_mission(
    payload: MissionCreatePayload,
    request: Request,
    user: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_gamification_service().create_mission(
        payload=payload.model_dump(),
        user_uid=user.uid,
    )
    return success_response(data, request_id=request_id)


@router.patch("/missions/{mission_id}")
def update_mission(
    mission_id: str,
    payload: MissionUpdatePayload,
    request: Request,
    user: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_gamification_service().update_mission(
        mission_id=mission_id,
        payload=payload.model_dump(exclude_none=True),
        user_uid=user.uid,
    )
    return success_response(data, request_id=request_id)


@router.delete("/missions/{mission_id}", status_code=204)
def delete_mission(
    mission_id: str,
    request: Request,
    user: UserContext = ADMIN_USER_DEP,
):
    get_gamification_service().delete_mission(mission_id=mission_id)


@router.post("/leaderboard/recalculate")
def recalculate_leaderboard(
    request: Request,
    user: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_gamification_service().recalculate_leaderboard(period_type="weekly")
    return success_response(data, request_id=request_id)


def _format_ts(ts) -> str | None:
    if ts is None:
        return None
    if hasattr(ts, "isoformat"):
        return ts.isoformat()
    return str(ts)
