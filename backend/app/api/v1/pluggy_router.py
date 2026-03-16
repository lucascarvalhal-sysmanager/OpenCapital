from __future__ import annotations

import structlog
from fastapi import APIRouter

from app.api.deps import CURRENT_USER_DEP
from app.core.exceptions import AppException
from app.core.response import success_response
from app.core.security import UserContext
from app.schemas.pluggy import ConnectTokenResponse, PluggyItemListResponse, PluggyItemResponse, RegisterItemRequest
from app.services.audit_service import AuditService
from app.services.pluggy_service import PluggyError, PluggyService, PluggyTransientError

logger = structlog.get_logger("pluggy_router")

router = APIRouter(prefix="/api/v1/pluggy", tags=["pluggy"])

_pluggy_service: PluggyService | None = None
_audit_service: AuditService | None = None


def _get_pluggy_service() -> PluggyService:
    global _pluggy_service  # noqa: PLW0603
    if _pluggy_service is None:
        _pluggy_service = PluggyService()
    return _pluggy_service


def _get_audit_service() -> AuditService:
    global _audit_service  # noqa: PLW0603
    if _audit_service is None:
        _audit_service = AuditService()
    return _audit_service


@router.post("/connect-token")
def create_connect_token(user: UserContext = CURRENT_USER_DEP) -> dict:
    """Generate a Pluggy Connect Token for the authenticated trader."""
    try:
        svc = _get_pluggy_service()
        access_token = svc.create_connect_token(user.uid)
        return success_response(ConnectTokenResponse(accessToken=access_token).model_dump())
    except (PluggyError, PluggyTransientError) as exc:
        logger.error("pluggy_connect_token_error", user_id=user.uid, error=str(exc))
        raise AppException(
            code="PLUGGY_ERROR",
            detail="Erro ao gerar token de conexao Pluggy.",
            status_code=502,
        ) from exc


@router.post("/items", status_code=201)
def register_item(
    body: RegisterItemRequest,
    user: UserContext = CURRENT_USER_DEP,
) -> dict:
    """Register a newly connected Pluggy item."""
    audit = _get_audit_service()
    try:
        svc = _get_pluggy_service()
        item_doc = svc.register_item(user.uid, body.itemId)
        audit.log_flow_execution(
            agent_slug="pluggy",
            user_id=user.uid,
            input_data={"item_id": body.itemId},
            output_data={"status": "connected", "institution": item_doc.get("institution_name")},
            status="success",
        )
        return success_response({"item": PluggyItemResponse(**item_doc).model_dump()})
    except (PluggyError, PluggyTransientError) as exc:
        audit.log_flow_execution(
            agent_slug="pluggy",
            user_id=user.uid,
            input_data={"item_id": body.itemId},
            output_data=None,
            status="error",
            error_detail=str(exc),
        )
        logger.error("pluggy_register_item_error", user_id=user.uid, item_id=body.itemId, error=str(exc))
        raise AppException(
            code="PLUGGY_ERROR",
            detail="Erro ao registrar item Pluggy.",
            status_code=502,
        ) from exc


@router.get("/items")
def list_items(user: UserContext = CURRENT_USER_DEP) -> dict:
    """List connected Pluggy items for the authenticated trader."""
    try:
        svc = _get_pluggy_service()
        items = svc.list_items(user.uid)
        return success_response(
            PluggyItemListResponse(items=[PluggyItemResponse(**i) for i in items]).model_dump()
        )
    except (PluggyError, PluggyTransientError) as exc:
        logger.error("pluggy_list_items_error", user_id=user.uid, error=str(exc))
        raise AppException(
            code="PLUGGY_ERROR",
            detail="Erro ao listar itens Pluggy.",
            status_code=502,
        ) from exc


@router.delete("/items/{item_id}")
def disconnect_item(
    item_id: str,
    user: UserContext = CURRENT_USER_DEP,
) -> dict:
    """Disconnect a Pluggy item (soft-delete)."""
    audit = _get_audit_service()
    try:
        svc = _get_pluggy_service()
        svc.disconnect_item(user.uid, item_id)
        audit.log_flow_execution(
            agent_slug="pluggy",
            user_id=user.uid,
            input_data={"item_id": item_id},
            output_data={"status": "disconnected"},
            status="success",
        )
        return success_response({"message": "Instituicao desconectada com sucesso."})
    except (PluggyError, PluggyTransientError) as exc:
        audit.log_flow_execution(
            agent_slug="pluggy",
            user_id=user.uid,
            input_data={"item_id": item_id},
            output_data=None,
            status="error",
            error_detail=str(exc),
        )
        logger.error("pluggy_disconnect_error", user_id=user.uid, item_id=item_id, error=str(exc))
        raise AppException(
            code="PLUGGY_ERROR",
            detail="Erro ao desconectar item Pluggy.",
            status_code=502,
        ) from exc
