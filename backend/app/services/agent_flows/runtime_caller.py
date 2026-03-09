"""Shared HTTP caller for agent flows.

Encapsulates the HTTP call to the remote agent runtime, with retry and
error handling. Flow handlers delegate the actual remote call here.
"""
from __future__ import annotations

import json
from typing import Any

import httpx
import structlog

from app.core.config import get_settings
from app.core.exceptions import AppException
from app.services.agent_flows.base import FlowContext

logger = structlog.get_logger("agent_flows")


async def call_runtime(ctx: FlowContext) -> dict[str, Any]:
    """Call the remote agent runtime and return the normalized result.

    Returns a dict with keys: kind, data, renderer_key, session_id.
    Raises AppException on transient or non-transient errors.
    """
    settings = get_settings()
    timeout = settings.agent_runtime_timeout_seconds

    body: dict[str, Any] = {
        "input": ctx.user_input,
        "user_id": ctx.user_id,
    }
    if ctx.metadata:
        body["metadata"] = ctx.metadata
    if ctx.image_base64:
        body["image_base64"] = ctx.image_base64

    headers: dict[str, str] = {}
    if ctx.request_id:
        headers["X-Request-ID"] = ctx.request_id

    url = ctx.runtime_endpoint.rstrip("/")

    logger.info(
        "agent_flow_call",
        slug=ctx.slug,
        url=url,
        user_id=ctx.user_id,
        request_id=ctx.request_id,
    )

    async with httpx.AsyncClient(timeout=timeout) as client:
        try:
            response = await client.post(url, json=body, headers=headers)
        except httpx.TimeoutException as exc:
            logger.warning("agent_flow_timeout", slug=ctx.slug, error=str(exc))
            raise AppException(
                code="AGENT_RUNTIME_UNAVAILABLE",
                detail="Agente temporariamente indisponivel (timeout)",
                status_code=503,
            ) from exc
        except httpx.ConnectError as exc:
            logger.warning("agent_flow_connect_error", slug=ctx.slug, error=str(exc))
            raise AppException(
                code="AGENT_RUNTIME_UNAVAILABLE",
                detail="Agente temporariamente indisponivel (conexao recusada)",
                status_code=503,
            ) from exc

    if response.status_code >= 500:
        logger.warning(
            "agent_flow_server_error",
            slug=ctx.slug,
            status=response.status_code,
        )
        raise AppException(
            code="AGENT_RUNTIME_UNAVAILABLE",
            detail="Agente temporariamente indisponivel",
            status_code=503,
        )

    if response.status_code >= 400:
        detail = response.text[:200]
        raise AppException(
            code="AGENT_RUNTIME_ERROR",
            detail=f"Erro do runtime: {detail}",
            status_code=response.status_code,
        )

    raw = response.json()
    return _normalize_response(raw)


def _normalize_response(raw: Any) -> dict[str, Any]:
    """Normalize heterogeneous runtime responses into a standard dict."""
    if isinstance(raw, dict):
        # If it has a "result" key, extract it
        result = raw.get("result", raw)
        if isinstance(result, dict):
            return {
                "kind": result.get("kind", "markdown"),
                "data": result.get("data", result),
                "renderer_key": result.get("renderer_key"),
                "session_id": raw.get("session_id"),
            }
        return {
            "kind": "markdown",
            "data": result,
            "renderer_key": None,
            "session_id": raw.get("session_id"),
        }

    # ADK event array
    if isinstance(raw, list):
        text = _extract_text_from_adk_events(raw)
        return {
            "kind": "markdown",
            "data": text,
            "renderer_key": None,
            "session_id": None,
        }

    return {
        "kind": "markdown",
        "data": str(raw),
        "renderer_key": None,
        "session_id": None,
    }


def _extract_text_from_adk_events(events: list) -> str:
    """Extract final model text from ADK event array."""
    for event in reversed(events):
        if not isinstance(event, dict):
            continue
        content = event.get("content")
        if not isinstance(content, dict) or content.get("role") != "model":
            continue
        parts = content.get("parts")
        if not isinstance(parts, list):
            continue
        for part in parts:
            if not isinstance(part, dict) or part.get("thought"):
                continue
            text = part.get("text")
            if text and isinstance(text, str):
                return text.strip()
    return ""
