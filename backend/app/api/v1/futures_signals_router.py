"""Endpoints for B3 Futures (WIN/WDO) day trade signals.

GET  /api/v1/signals/futures          - All futures signals
GET  /api/v1/signals/futures/{symbol} - Signal for WIN or WDO contract
POST /api/v1/signals/futures/refresh  - Refresh futures signals (Cloud Scheduler)
POST /api/v1/signals/futures/validate - Validate futures signals (Cloud Scheduler)
"""
from fastapi import APIRouter, Header, Query, Request

from app.core.config import get_settings
from app.core.exceptions import AppException
from app.core.response import success_response
from app.services.futures_signal_service import get_futures_signal_service

router = APIRouter(prefix="/api/v1/signals/futures", tags=["signals-futures"])


@router.get("")
def list_futures_signals(request: Request) -> dict:
    """Return all cached futures signals (WIN/WDO)."""
    service = get_futures_signal_service()
    data = service.get_all_signals()
    request_id = getattr(request.state, "request_id", None)
    return success_response(data, request_id=request_id)


@router.get("/{symbol}")
def get_futures_signal(symbol: str, request: Request) -> dict:
    """Return the cached signal for a specific futures contract."""
    service = get_futures_signal_service()
    signal = service.get_signal(symbol)
    if signal is None:
        raise AppException(
            code="SIGNAL_NOT_FOUND",
            detail=f"No futures signal for {symbol.upper()}. Try POST /refresh first.",
            status_code=404,
        )
    request_id = getattr(request.state, "request_id", None)
    return success_response(signal, request_id=request_id)


@router.post("/refresh")
def refresh_futures_signals(
    request: Request,
    force: bool = Query(False, description="Force LLM hydration for all symbols"),
    x_sync_secret: str | None = Header(None, alias="X-Sync-Secret"),
) -> dict:
    """Refresh futures signals from BigQuery. Called by Cloud Scheduler every minute."""
    settings = get_settings()
    if settings.signals_sync_secret and x_sync_secret != settings.signals_sync_secret:
        raise AppException(code="UNAUTHORIZED", detail="Invalid or missing X-Sync-Secret", status_code=401)
    service = get_futures_signal_service()
    result = service.refresh(force_hydration=force)
    request_id = getattr(request.state, "request_id", None)
    return success_response(result, request_id=request_id)


@router.post("/validate")
def validate_futures_signals(
    request: Request,
    date: str | None = Query(None, description="Date to validate (YYYY-MM-DD)"),
    x_sync_secret: str | None = Header(None, alias="X-Sync-Secret"),
) -> dict:
    """Validate futures signals against actual outcomes."""
    settings = get_settings()
    if settings.signals_sync_secret and x_sync_secret != settings.signals_sync_secret:
        raise AppException(code="UNAUTHORIZED", detail="Invalid or missing X-Sync-Secret", status_code=401)
    service = get_futures_signal_service()
    result = service.validate_signals(date=date)
    request_id = getattr(request.state, "request_id", None)
    return success_response(result, request_id=request_id)
