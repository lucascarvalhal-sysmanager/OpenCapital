"""Orchestrates agent flow execution.

This is the main entry point for running an agent flow. It:
1. Validates the slug is supported by code
2. Resolves the endpoint from the admin registry
3. Delegates to the flow handler
4. Logs the execution to audit_logs
5. Returns the standardized result
"""
from __future__ import annotations

from time import perf_counter
from typing import Any

import structlog

from app.core.exceptions import AppException
from app.services.agent_config_resolver import AgentConfigResolver
from app.services.agent_flows.base import FlowContext
from app.services.agent_flows.catalog import get_flow_handler, is_supported_slug
from app.services.audit_service import AuditService
from app.services.flow_result_service import FlowResultService

logger = structlog.get_logger("agent_flows")


class AgentFlowService:
    def __init__(
        self,
        resolver: AgentConfigResolver | None = None,
        audit_service: AuditService | None = None,
        flow_result_service: FlowResultService | None = None,
    ) -> None:
        self.resolver = resolver or AgentConfigResolver()
        self.audit_service = audit_service or AuditService()
        self.flow_result_service = flow_result_service or FlowResultService()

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
        effective_input = str(user_input or "").strip() or "Ola"
        ctx = FlowContext(
            slug=normalized_slug,
            runtime_endpoint=runtime_endpoint,
            user_input=effective_input,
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

        try:
            result = await handler(ctx)
        except AppException:
            duration_ms = int((perf_counter() - started_at) * 1000)
            # Log failed execution
            self._log_execution(
                slug=normalized_slug,
                user_id=user_id,
                input_data=effective_input,
                output_data=None,
                status="error",
                request_id=request_id,
                duration_ms=duration_ms,
                error_detail="Flow execution failed",
            )
            raise
        except Exception as exc:
            duration_ms = int((perf_counter() - started_at) * 1000)
            self._log_execution(
                slug=normalized_slug,
                user_id=user_id,
                input_data=effective_input,
                output_data=None,
                status="error",
                request_id=request_id,
                duration_ms=duration_ms,
                error_detail=str(exc),
            )
            raise

        duration_ms = int((perf_counter() - started_at) * 1000)
        logger.info(
            "agent_flow_complete",
            slug=normalized_slug,
            agent_id=agent_config["id"],
            duration_ms=duration_ms,
            request_id=request_id,
        )

        # 5. Log successful execution
        self._log_execution(
            slug=normalized_slug,
            user_id=user_id,
            input_data=effective_input,
            output_data=result.data,
            status="success",
            request_id=request_id,
            duration_ms=duration_ms,
            extra=result.extra,
        )

        # 6. Persist result to user history (never raises)
        result_id = self._save_result(
            user_id=user_id,
            agent_slug=normalized_slug,
            agent_name=agent_config["name"],
            user_input=effective_input,
            result=result,
            duration_ms=duration_ms,
            request_id=request_id,
            image_base64=image_base64,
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
            "result_id": result_id,
            "session_id": result.session_id,
            "status": "success",
            "duration_ms": duration_ms,
        }

    def _save_result(
        self,
        *,
        user_id: str,
        agent_slug: str,
        agent_name: str,
        user_input: str,
        result: Any,
        duration_ms: int,
        request_id: str | None,
        image_base64: str | None,
    ) -> str | None:
        """Persist flow result to user history. Never raises."""
        try:
            return self.flow_result_service.save_result(
                user_id=user_id,
                agent_slug=agent_slug,
                agent_name=agent_name,
                user_input=user_input,
                result_kind=result.kind,
                result_data=result.data,
                renderer_key=result.renderer_key,
                duration_ms=duration_ms,
                request_id=request_id,
                image_base64=image_base64,
            )
        except Exception as exc:
            logger.warning(
                "flow_result_save_failed",
                slug=agent_slug,
                error=str(exc),
            )
            return None

    def _log_execution(
        self,
        *,
        slug: str,
        user_id: str,
        input_data: Any,
        output_data: Any,
        status: str,
        request_id: str | None,
        duration_ms: int,
        error_detail: str | None = None,
        extra: dict[str, Any] | None = None,
    ) -> None:
        """Log flow execution to audit_logs. Never raises."""
        try:
            self.audit_service.log_flow_execution(
                agent_slug=slug,
                user_id=user_id,
                input_data=input_data,
                output_data=output_data,
                status=status,
                request_id=request_id,
                duration_ms=duration_ms,
                error_detail=error_detail,
                extra=extra,
            )
        except Exception as exc:
            logger.warning(
                "audit_log_failed",
                slug=slug,
                error=str(exc),
            )
