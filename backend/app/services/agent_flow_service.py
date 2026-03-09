"""Orchestrates agent flow execution.

This is the main entry point for running an agent flow. It:
1. Validates the slug is supported by code
2. Resolves the endpoint from the admin registry
3. Delegates to the flow handler
4. Returns the standardized result
"""
from __future__ import annotations

from time import perf_counter
from typing import Any

import structlog

from app.core.exceptions import AppException
from app.services.agent_config_resolver import AgentConfigResolver
from app.services.agent_flows.base import FlowContext
from app.services.agent_flows.catalog import get_flow_handler, is_supported_slug

logger = structlog.get_logger("agent_flows")


class AgentFlowService:
    def __init__(self, resolver: AgentConfigResolver | None = None) -> None:
        self.resolver = resolver or AgentConfigResolver()

    async def run_flow(
        self,
        *,
        slug: str,
        user_input: str,
        user_id: str,
        request_id: str | None = None,
        image_base64: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Execute a flow for the given agent slug."""
        normalized_slug = str(slug or "").strip().lower()

        # 1. Check slug is supported by code
        if not is_supported_slug(normalized_slug):
            raise AppException(
                code="AGENT_NOT_FOUND",
                detail=f"Agente '{normalized_slug}' nao e suportado pela plataforma",
                status_code=404,
            )

        # 2. Resolve endpoint from admin registry
        agent_config = self.resolver.resolve_by_slug(normalized_slug)
        runtime_endpoint = agent_config["runtime_endpoint"]

        # 3. Get flow handler
        handler = get_flow_handler(normalized_slug)
        if handler is None:
            raise AppException(
                code="AGENT_NOT_FOUND",
                detail=f"Flow handler nao encontrado para '{normalized_slug}'",
                status_code=404,
            )

        # 4. Build context and execute flow
        ctx = FlowContext(
            slug=normalized_slug,
            runtime_endpoint=runtime_endpoint,
            user_input=str(user_input or "").strip() or "Ola",
            user_id=user_id,
            request_id=request_id,
            image_base64=image_base64,
            metadata=metadata or {},
        )

        started_at = perf_counter()
        logger.info(
            "agent_flow_start",
            slug=normalized_slug,
            agent_id=agent_config["id"],
            user_id=user_id,
            request_id=request_id,
        )

        result = await handler(ctx)

        duration_ms = int((perf_counter() - started_at) * 1000)
        logger.info(
            "agent_flow_complete",
            slug=normalized_slug,
            agent_id=agent_config["id"],
            duration_ms=duration_ms,
            request_id=request_id,
        )

        return {
            "agent_id": agent_config["id"],
            "slug": normalized_slug,
            "name": agent_config["name"],
            "result": {
                "kind": result.kind,
                "data": result.data,
                "renderer_key": result.renderer_key,
            },
            "session_id": result.session_id,
            "status": "success",
            "duration_ms": duration_ms,
        }
