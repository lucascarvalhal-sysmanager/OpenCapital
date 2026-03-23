"""Endpoints for trade signal retrieval and refresh.

GET  /api/v1/signals              - All signals (cached)
GET  /api/v1/signals/{symbol}     - Signal for a specific symbol (cached)
POST /api/v1/signals/refresh      - Trigger signal engine refresh (Cloud Scheduler, every 1 min)
POST /api/v1/signals/validate     - Validate previous day signals (Cloud Scheduler, daily)
"""
from fastapi import APIRouter, Header, Query, Request

from app.core.config import get_settings
from app.core.exceptions import AppException
from app.core.response import success_response
from app.services.signal_service import get_signal_service

router = APIRouter(prefix="/api/v1/signals", tags=["signals"])


@router.get("")
def list_signals(request: Request) -> dict:
    """Return all cached signals for all symbols."""
    service = get_signal_service()
    data = service.get_all_signals()
    request_id = getattr(request.state, "request_id", None)
    return success_response(data, request_id=request_id)


@router.get("/{symbol}")
def get_signal(symbol: str, request: Request) -> dict:
    """Return the cached signal for a specific symbol."""
    service = get_signal_service()
    signal = service.get_signal(symbol)
    if signal is None:
        raise AppException(
            code="SIGNAL_NOT_FOUND",
            detail=f"No signal available for {symbol.upper()}. Try POST /refresh first.",
            status_code=404,
        )
    request_id = getattr(request.state, "request_id", None)
    return success_response(signal, request_id=request_id)


@router.post("/refresh")
def refresh_signals(
    request: Request,
    x_sync_secret: str | None = Header(None, alias="X-Sync-Secret"),
) -> dict:
    """Refresh signals from BigQuery. Called by Cloud Scheduler every minute.

    Protected by X-Sync-Secret header (same pattern as pluggy sync).
    """
    settings = get_settings()
    if settings.signals_sync_secret and x_sync_secret != settings.signals_sync_secret:
        raise AppException(
            code="UNAUTHORIZED",
            detail="Invalid or missing X-Sync-Secret header",
            status_code=401,
        )

    service = get_signal_service()
    result = service.refresh()
    request_id = getattr(request.state, "request_id", None)
    return success_response(result, request_id=request_id)


@router.post("/validate")
def validate_signals(
    request: Request,
    date: str | None = Query(None, description="Date to validate (YYYY-MM-DD). Defaults to yesterday."),
    x_sync_secret: str | None = Header(None, alias="X-Sync-Secret"),
) -> dict:
    """Validate previous day's signals against actual outcomes.

    Called by Cloud Scheduler once per day (e.g. 06:00 BRT).
    Checks if each signal hit TP1, TP2, stop loss, or expired.
    """
    settings = get_settings()
    if settings.signals_sync_secret and x_sync_secret != settings.signals_sync_secret:
        raise AppException(
            code="UNAUTHORIZED",
            detail="Invalid or missing X-Sync-Secret header",
            status_code=401,
        )

    service = get_signal_service()
    result = service.validate_signals(date=date)
    request_id = getattr(request.state, "request_id", None)
    return success_response(result, request_id=request_id)
