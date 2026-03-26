from __future__ import annotations

from datetime import UTC, datetime

import structlog
from fastapi import APIRouter, Header, Query

from app.api.deps import ACTIVE_SUBSCRIPTION_DEP
from app.core.config import get_settings
from app.core.exceptions import AppException
from app.core.response import success_response
from app.core.security import UserContext
from app.schemas.pluggy import (
    ConnectTokenResponse,
    InvestmentListResponse,
    InvestmentResponse,
    PluggyItemListResponse,
    PluggyItemResponse,
    PortfolioSummaryResponse,
    PortfolioTypeBreakdown,
    RegisterItemRequest,
    SyncAllResultResponse,
    SyncResultResponse,
    TransactionListResponse,
    TransactionResponse,
)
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
def create_connect_token(user: UserContext = ACTIVE_SUBSCRIPTION_DEP) -> dict:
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
    user: UserContext = ACTIVE_SUBSCRIPTION_DEP,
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
def list_items(user: UserContext = ACTIVE_SUBSCRIPTION_DEP) -> dict:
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
    user: UserContext = ACTIVE_SUBSCRIPTION_DEP,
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


SYNC_COOLDOWN_SECONDS = 15 * 60  # 15 minutes


@router.post("/items/{item_id}/sync")
def sync_item(
    item_id: str,
    user: UserContext = ACTIVE_SUBSCRIPTION_DEP,
) -> dict:
    """Trigger manual sync for a specific Pluggy item."""
    svc = _get_pluggy_service()

    # Rate limit: check last_manual_sync_at
    db = svc._get_db()
    item_ref = (
        db.collection("users").document(user.uid)
        .collection("pluggy_items").document(item_id)
    )
    item_doc = item_ref.get()
    if not item_doc.exists:
        raise AppException(code="NOT_FOUND", detail="Item nao encontrado.", status_code=404)

    item_data = item_doc.to_dict()
    last_manual = item_data.get("last_manual_sync_at")
    if last_manual:
        try:
            last_dt = datetime.fromisoformat(last_manual)
            elapsed = (datetime.now(UTC) - last_dt).total_seconds()
            if elapsed < SYNC_COOLDOWN_SECONDS:
                remaining = int(SYNC_COOLDOWN_SECONDS - elapsed)
                raise AppException(
                    code="RATE_LIMITED",
                    detail=f"Sync manual disponivel em {remaining} segundos.",
                    status_code=429,
                )
        except (ValueError, TypeError):
            pass  # Invalid date format — allow sync

    try:
        result = svc.sync_item_investments(user.uid, item_id)
        # Update last_manual_sync_at
        item_ref.update({"last_manual_sync_at": datetime.now(UTC).isoformat()})
        return success_response(SyncResultResponse(**result).model_dump())
    except (PluggyError, PluggyTransientError) as exc:
        logger.error("pluggy_sync_item_error", user_id=user.uid, item_id=item_id, error=str(exc))
        raise AppException(
            code="PLUGGY_ERROR",
            detail="Erro ao sincronizar item.",
            status_code=502,
        ) from exc


@router.post("/sync-all")
def sync_all(
    x_sync_secret: str | None = Header(default=None, alias="X-Sync-Secret"),
) -> dict:
    """Batch sync all active items for all users. Called by Cloud Run Scheduler."""
    settings = get_settings()
    expected = settings.pluggy_sync_secret
    if not expected or x_sync_secret != expected:
        raise AppException(code="UNAUTHORIZED", detail="Invalid sync secret.", status_code=401)

    svc = _get_pluggy_service()
    result = svc.sync_all_items()
    return success_response(SyncAllResultResponse(**result).model_dump())


@router.get("/investments")
def list_investments(user: UserContext = ACTIVE_SUBSCRIPTION_DEP) -> dict:
    """List all active investments for the authenticated trader."""
    svc = _get_pluggy_service()
    investments = svc.list_investments(user.uid)
    return success_response(
        InvestmentListResponse(
            investments=[InvestmentResponse(**i) for i in investments],
        ).model_dump()
    )


@router.get("/transactions")
def list_transactions(
    period: str = Query(default="all"),
    item_id: str | None = Query(default=None),
    user: UserContext = ACTIVE_SUBSCRIPTION_DEP,
) -> dict:
    """List investment transactions with optional filters."""
    svc = _get_pluggy_service()
    txns = svc.list_transactions(
        user.uid, period=period, item_id=item_id,
    )
    return success_response(
        TransactionListResponse(
            transactions=[TransactionResponse(**t) for t in txns],
        ).model_dump()
    )


@router.get("/portfolio/summary")
def portfolio_summary(user: UserContext = ACTIVE_SUBSCRIPTION_DEP) -> dict:
    """Get consolidated portfolio summary."""
    svc = _get_pluggy_service()
    summary = svc.get_portfolio_summary(user.uid)
    by_type = [PortfolioTypeBreakdown(**b) for b in summary["by_type"]]
    return success_response(
        PortfolioSummaryResponse(
            total_balance=summary["total_balance"],
            by_type=by_type,
            institutions_count=summary["institutions_count"],
            investments_count=summary["investments_count"],
        ).model_dump()
    )
