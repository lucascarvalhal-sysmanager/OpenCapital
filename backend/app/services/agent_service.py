from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from time import perf_counter
from typing import Any

import structlog
from firebase_admin import firestore

from app.core.config import get_settings
from app.core.exceptions import AppException
from app.core.firebase import get_firebase_app
from app.services.agent_provider import CloudRunAgentProvider, NonTransientProviderError, TransientProviderError
from app.services.audit_service import AuditService

logger = structlog.get_logger("agent_runtime")


@dataclass(slots=True)
class _CircuitBreakerState:
    failure_count: int = 0
    open_until: datetime | None = None


class AgentService:
    def __init__(self, db_client=None, provider=None) -> None:
        self.db = db_client or firestore.client(app=get_firebase_app())
        self.settings = get_settings()
        self._breaker_by_agent: dict[str, _CircuitBreakerState] = {}
        self.audit_service = AuditService(db_client=self.db)
        self.provider = provider or CloudRunAgentProvider()

    @staticmethod
    def _now() -> datetime:
        return datetime.now(UTC)

    @staticmethod
    def _to_float(value: Any, default: float) -> float:
        if isinstance(value, (int, float)):
            return float(value)
        if isinstance(value, str):
            try:
                return float(value)
            except ValueError:
                return default
        return default

    def _get_agent_config(self, agent_id: str) -> dict[str, Any]:
        normalized_id = str(agent_id or "").strip()
        if not normalized_id:
            raise AppException(code="AGENT_NOT_FOUND", detail="Agente nao encontrado", status_code=404)

        snapshot = self.db.collection("agent_configs").document(normalized_id).get()
        if not getattr(snapshot, "exists", False):
            # Fallback: check agent_registry (admin-managed collection)
            snapshot = self.db.collection("agent_registry").document(normalized_id).get()
        if not getattr(snapshot, "exists", False):
            raise AppException(code="AGENT_NOT_FOUND", detail="Agente nao encontrado", status_code=404)

        payload = snapshot.to_dict() if hasattr(snapshot, "to_dict") else {}
        if not isinstance(payload, dict):
            payload = {}
        payload.setdefault("id", normalized_id)

        # Retrocompatibility: engine_endpoint -> runtime_endpoint
        if "engine_endpoint" in payload and "runtime_endpoint" not in payload:
            payload["runtime_endpoint"] = payload.pop("engine_endpoint")
        elif "engine_endpoint" in payload:
            payload.pop("engine_endpoint", None)

        # Defaults for legacy docs
        payload.setdefault("interaction_mode", "conversation")
        payload.setdefault("transport_mode", "request_response")
        payload.setdefault("result_mode", "markdown")
        payload.setdefault("renderer_key", None)
        payload.setdefault("supports_session", True)

        return payload

    @staticmethod
    def _is_active(agent: dict[str, Any]) -> bool:
        return str(agent.get("status") or "").strip().lower() == "active"

    @staticmethod
    def _resolve_timeout(agent: dict[str, Any], default_timeout: float) -> float:
        config = agent.get("config") if isinstance(agent.get("config"), dict) else {}
        timeout_from_config = config.get("timeout_seconds") if isinstance(config, dict) else None
        timeout = AgentService._to_float(timeout_from_config, default_timeout)
        return timeout if timeout > 0 else default_timeout

    def _is_circuit_open(self, agent_id: str) -> bool:
        state = self._breaker_by_agent.get(agent_id)
        if not state or not state.open_until:
            return False
        return self._now() < state.open_until

    def _record_success(self, agent_id: str) -> None:
        self._breaker_by_agent[agent_id] = _CircuitBreakerState()

    def _record_failure_and_maybe_open(self, agent_id: str) -> None:
        state = self._breaker_by_agent.get(agent_id, _CircuitBreakerState())
        state.failure_count += 1

        threshold = max(1, int(self.settings.agent_runtime_circuit_breaker_failure_threshold))
        if state.failure_count >= threshold:
            cooldown = max(1, int(self.settings.agent_runtime_circuit_breaker_cooldown_seconds))
            state.open_until = self._now() + timedelta(seconds=cooldown)
            logger.warning(
                "agent_runtime_circuit_opened",
                agent_id=agent_id,
                failure_count=state.failure_count,
                open_until=state.open_until.isoformat(),
            )
        self._breaker_by_agent[agent_id] = state

    async def _invoke_once(
        self,
        *,
        agent_id: str,
        runtime_endpoint: str,
        user_input: str,
        session_id: str | None,
        metadata: dict[str, Any] | None,
        timeout_seconds: float,
        request_id: str | None,
        attempt: int,
    ) -> dict[str, Any]:
        started_at = perf_counter()
        try:
            result = await self.provider.invoke(
                runtime_endpoint=runtime_endpoint,
                user_input=user_input,
                session_id=session_id,
                metadata=metadata,
                timeout_seconds=timeout_seconds,
                request_id=request_id,
            )
            duration_ms = int((perf_counter() - started_at) * 1000)
            logger.info(
                "agent_runtime_call_success",
                request_id=request_id,
                agent_id=agent_id,
                status="success",
                attempt=attempt,
                duration_ms=duration_ms,
            )
            return result
        except NonTransientProviderError:
            raise
        except TransientProviderError:
            duration_ms = int((perf_counter() - started_at) * 1000)
            logger.warning(
                "agent_runtime_call_failure",
                request_id=request_id,
                agent_id=agent_id,
                status="error",
                attempt=attempt,
                duration_ms=duration_ms,
            )
            raise
        except Exception as exc:
            duration_ms = int((perf_counter() - started_at) * 1000)
            logger.warning(
                "agent_runtime_call_failure",
                request_id=request_id,
                agent_id=agent_id,
                status="error",
                attempt=attempt,
                duration_ms=duration_ms,
                error=str(exc),
            )
            raise TransientProviderError(str(exc)) from exc

    async def _invoke_with_retry(
        self,
        *,
        agent_id: str,
        runtime_endpoint: str,
        user_input: str,
        session_id: str | None,
        metadata: dict[str, Any] | None,
        timeout_seconds: float,
        request_id: str | None,
    ) -> dict[str, Any]:
        attempts = max(1, int(self.settings.agent_runtime_retry_attempts))
        min_wait = max(0.1, float(self.settings.agent_runtime_backoff_min_seconds))
        max_wait = max(min_wait, float(self.settings.agent_runtime_backoff_max_seconds))

        last_exc: Exception | None = None
        for attempt in range(1, attempts + 1):
            try:
                return await self._invoke_once(
                    agent_id=agent_id,
                    runtime_endpoint=runtime_endpoint,
                    user_input=user_input,
                    session_id=session_id,
                    metadata=metadata,
                    timeout_seconds=timeout_seconds,
                    request_id=request_id,
                    attempt=attempt,
                )
            except NonTransientProviderError:
                raise
            except TransientProviderError as transient_exc:
                last_exc = transient_exc
                if attempt >= attempts:
                    break
                await asyncio.sleep(min(max_wait, min_wait * (2 ** (attempt - 1))))
                continue

        raise TransientProviderError(
            str(last_exc) if last_exc else "Agent runtime unavailable"
        )

    def _load_user_profile(self, *, user_id: str) -> dict[str, Any]:
        snapshot = self.db.collection("users").document(user_id).get()
        if not getattr(snapshot, "exists", False):
            return {}
        payload = snapshot.to_dict() if hasattr(snapshot, "to_dict") else {}
        if not isinstance(payload, dict):
            return {}
        return payload

    @staticmethod
    def _merge_state(base: dict[str, Any], overrides: dict[str, Any]) -> dict[str, Any]:
        merged = dict(base)
        for key, value in overrides.items():
            if isinstance(value, dict) and isinstance(merged.get(key), dict):
                merged[key] = AgentService._merge_state(merged[key], value)
            else:
                merged[key] = value
        return merged

    @staticmethod
    def _compose_input_with_state(*, user_input: str, session_state: dict[str, Any]) -> str:
        state_blob = json.dumps(session_state, ensure_ascii=False)
        return f"[SESSION_STATE]{state_blob}[/SESSION_STATE]\n{user_input}"

    def _build_user_context(self, *, user_id: str, agent: dict[str, Any]) -> dict[str, Any]:
        user_profile = self._load_user_profile(user_id=user_id)
        return {
            "userName": user_profile.get("user_name")
            or user_profile.get("display_name")
            or user_profile.get("name")
            or user_profile.get("email")
            or user_id,
            "investmentProfile": user_profile.get("investment_profile"),
            "investmentMode": user_profile.get("investment_mode"),
            "experienceYears": user_profile.get("experience_years"),
            "riskToleranceLevel": user_profile.get("risk_tolerance_level"),
            "marketKnowledge": user_profile.get("market_knowledge"),
            "agentId": str(agent.get("id") or ""),
            "agentType": agent.get("type"),
            "agentMarkets": agent.get("markets") if isinstance(agent.get("markets"), list) else [],
            "userId": user_id,
        }

    @staticmethod
    def _try_parse_json(text: str) -> Any:
        """Try to parse JSON from text, handling markdown code fences."""
        stripped = text.strip()
        # Direct JSON
        try:
            return json.loads(stripped)
        except (json.JSONDecodeError, ValueError):
            pass
        # Markdown code fence: ```json ... ``` or ``` ... ```
        if stripped.startswith("```"):
            lines = stripped.split("\n")
            # Remove first line (```json) and last line (```)
            end = len(lines) - 1
            while end > 0 and not lines[end].strip().startswith("```"):
                end -= 1
            inner = "\n".join(lines[1:end]).strip()
            if inner:
                try:
                    return json.loads(inner)
                except (json.JSONDecodeError, ValueError):
                    pass
        return None

    @staticmethod
    def _extract_usage_metadata(raw: Any) -> dict[str, Any]:
        """Aggregate token usage and model info from ADK event array."""
        if not isinstance(raw, list):
            return {}

        model_version = None
        total_prompt = 0
        total_candidates = 0
        total_thoughts = 0
        total_tokens = 0

        for event in raw:
            if not isinstance(event, dict):
                continue
            if not model_version and event.get("modelVersion"):
                model_version = event["modelVersion"]
            usage = event.get("usageMetadata")
            if not isinstance(usage, dict):
                continue
            total_prompt += usage.get("promptTokenCount", 0)
            total_candidates += usage.get("candidatesTokenCount", 0)
            total_thoughts += usage.get("thoughtsTokenCount", 0)
            total_tokens += usage.get("totalTokenCount", 0)

        result: dict[str, Any] = {}
        if model_version:
            result["model"] = model_version
        if total_tokens > 0:
            result["tokens"] = {
                "prompt": total_prompt,
                "candidates": total_candidates,
                "thoughts": total_thoughts,
                "total": total_tokens,
            }
        return result

    @staticmethod
    def _normalize_runtime_response(raw: Any, *, result_mode: str) -> dict[str, Any]:
        """Normalize heterogeneous runtime responses into ``{result, session_id}``."""

        # Already canonical: ``{"result": {...}}``
        if isinstance(raw, dict) and "result" in raw:
            return raw

        # ADK event array: list of event dicts with ``content.parts``
        if isinstance(raw, list):
            return AgentService._normalize_adk_events(raw, result_mode=result_mode)

        # Fallback: wrap the raw dict itself
        if isinstance(raw, dict):
            return {"result": raw}

        return {"result": {"kind": "markdown", "data": str(raw)}}

    @staticmethod
    def _normalize_adk_events(events: list, *, result_mode: str) -> dict[str, Any]:
        """Extract the final model answer and session_id from an ADK event array."""
        final_text: str | None = None
        session_id: str | None = None

        # Walk events in reverse to find the last model response with visible text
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
                if not isinstance(part, dict):
                    continue
                # Skip thinking parts
                if part.get("thought"):
                    continue
                text = part.get("text")
                if text and isinstance(text, str):
                    final_text = text.strip()
                    break

            if final_text is not None:
                # Extract session_id from stateDelta if available
                actions = event.get("actions")
                if isinstance(actions, dict):
                    state_delta = actions.get("stateDelta")
                    if isinstance(state_delta, dict) and state_delta:
                        session_id = event.get("invocationId")
                break

        if final_text is None:
            return {"result": {"kind": "markdown", "data": ""}}

        # Try to parse as JSON for structured_json mode
        data: Any = final_text
        kind = result_mode
        if result_mode == "structured_json":
            data = AgentService._try_parse_json(final_text)
            if data is None:
                data = final_text
                kind = "markdown"

        result: dict[str, Any] = {"result": {"kind": kind, "data": data}}
        if session_id:
            result["session_id"] = session_id
        return result

    def _build_envelope(
        self, *, agent: dict[str, Any], raw_result: dict[str, Any], session_id: str | None
    ) -> dict[str, Any]:
        agent_id = str(agent.get("id") or "")
        interaction_mode = agent.get("interaction_mode", "conversation")
        transport_mode = agent.get("transport_mode", "request_response")
        result_mode = agent.get("result_mode", "markdown")
        renderer_key = agent.get("renderer_key")

        result_data = raw_result.get("result")
        if result_data is None:
            result_data = raw_result

        result_kind = result_mode
        if isinstance(result_data, dict) and "kind" in result_data:
            result_kind = result_data.get("kind", result_mode)
            result_payload = result_data.get("data", result_data)
        else:
            result_payload = result_data

        if isinstance(result_data, dict) and "renderer_key" in result_data:
            renderer_key = result_data.get("renderer_key", renderer_key)

        return {
            "agent_id": agent_id,
            "interaction_mode": interaction_mode,
            "transport_mode": transport_mode,
            "session_id": raw_result.get("session_id") or session_id,
            "result": {
                "kind": result_kind,
                "renderer_key": renderer_key,
                "data": result_payload,
            },
        }

    async def invoke_agent(
        self,
        *,
        agent_id: str,
        user_input: str,
        session_id: str | None = None,
        request_id: str | None = None,
        caller_uid: str | None = None,
        image_base64: str | None = None,
        extra_metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        agent = self._get_agent_config(agent_id)
        normalized_agent_id = str(agent.get("id") or agent_id).strip()

        if not self._is_active(agent):
            raise AppException(
                code="AGENT_INACTIVE",
                detail="Agente inativo no registry",
                status_code=400,
            )

        runtime_endpoint = str(agent.get("runtime_endpoint") or "").strip()
        if not runtime_endpoint:
            raise AppException(
                code="AGENT_RUNTIME_ENDPOINT_MISSING",
                detail="Agente sem runtime_endpoint configurado",
                status_code=422,
            )

        if self._is_circuit_open(normalized_agent_id):
            raise AppException(
                code="AGENT_RUNTIME_UNAVAILABLE",
                detail="Agente temporariamente indisponivel",
                status_code=503,
            )

        timeout_seconds = self._resolve_timeout(agent, self.settings.agent_runtime_timeout_seconds)
        normalized_input = str(user_input or "").strip()
        if not normalized_input and not image_base64:
            normalized_input = "Ola"
        effective_user_id = (caller_uid or "anonymous").strip() or "anonymous"

        # Build metadata with user context
        metadata: dict[str, Any] | None = None
        if caller_uid and normalized_input.lower() != "ping":
            user_context = self._build_user_context(user_id=effective_user_id, agent=agent)
            normalized_input = self._compose_input_with_state(
                user_input=normalized_input,
                session_state=user_context,
            )
            metadata = user_context

        # Always pass user_id so provider can build deterministic session IDs
        metadata = metadata or {}
        metadata["user_id"] = effective_user_id

        # Merge caller-supplied metadata (e.g. news context for Klarifeed)
        if extra_metadata:
            metadata.update(extra_metadata)

        if image_base64:
            metadata["image_base64"] = image_base64

        # Pass app_name from agent config so provider can skip /list-apps discovery
        agent_app_name = str(agent.get("app_name") or "").strip()
        if agent_app_name:
            metadata = metadata or {}
            metadata["app_name"] = agent_app_name

        started_at = perf_counter()
        try:
            raw_result = await self._invoke_with_retry(
                agent_id=normalized_agent_id,
                runtime_endpoint=runtime_endpoint,
                user_input=normalized_input,
                session_id=session_id,
                metadata=metadata,
                timeout_seconds=timeout_seconds,
                request_id=request_id,
            )
        except NonTransientProviderError as exc:
            duration_ms = int((perf_counter() - started_at) * 1000)
            try:
                self.audit_service.log_flow_execution(
                    agent_slug=agent.get("slug") or normalized_agent_id,
                    user_id=effective_user_id,
                    input_data=normalized_input,
                    output_data=None,
                    status="error",
                    request_id=request_id,
                    duration_ms=duration_ms,
                    error_detail=str(exc),
                )
            except Exception:
                logger.warning("audit_log_failed", agent_id=normalized_agent_id, request_id=request_id)
            raise AppException(
                code="AGENT_RUNTIME_ERROR",
                detail=str(exc),
                status_code=exc.status_code,
            ) from exc
        except TransientProviderError as exc:
            duration_ms = int((perf_counter() - started_at) * 1000)
            self._record_failure_and_maybe_open(normalized_agent_id)
            logger.warning(
                "agent_runtime_unavailable",
                request_id=request_id,
                agent_id=normalized_agent_id,
                caller_uid=caller_uid,
                error=str(exc),
            )
            try:
                self.audit_service.log_flow_execution(
                    agent_slug=agent.get("slug") or normalized_agent_id,
                    user_id=effective_user_id,
                    input_data=normalized_input,
                    output_data=None,
                    status="error",
                    request_id=request_id,
                    duration_ms=duration_ms,
                    error_detail=str(exc),
                )
            except Exception:
                logger.warning("audit_log_failed", agent_id=normalized_agent_id, request_id=request_id)
            raise AppException(
                code="AGENT_RUNTIME_UNAVAILABLE",
                detail="Agente temporariamente indisponivel",
                status_code=503,
            ) from exc

        self._record_success(normalized_agent_id)
        result_mode = agent.get("result_mode", "markdown")
        usage_extra = self._extract_usage_metadata(raw_result)
        normalized_result = self._normalize_runtime_response(raw_result, result_mode=result_mode)
        envelope = self._build_envelope(agent=agent, raw_result=normalized_result, session_id=session_id)
        envelope["status"] = "success"
        envelope["duration_ms"] = int((perf_counter() - started_at) * 1000)

        # Audit log: record successful agent interaction
        try:
            self.audit_service.log_flow_execution(
                agent_slug=agent.get("slug") or normalized_agent_id,
                user_id=effective_user_id,
                input_data=normalized_input,
                output_data=envelope.get("result"),
                status="success",
                request_id=request_id,
                duration_ms=envelope["duration_ms"],
                extra=usage_extra or None,
            )
        except Exception:
            logger.warning("audit_log_failed", agent_id=normalized_agent_id, request_id=request_id)

        return envelope

    def submit_feedback(
        self,
        *,
        agent_id: str,
        recommendation_id: str,
        rating: int,
        comment: str | None,
        request_id: str | None = None,
        caller_uid: str | None = None,
    ) -> dict[str, Any]:
        user_id = (caller_uid or "").strip()
        if not user_id:
            raise AppException(
                code="UNAUTHORIZED",
                detail="Usuario nao autenticado",
                status_code=401,
            )
        return self.audit_service.submit_feedback(
            recommendation_id=recommendation_id,
            agent_id=agent_id,
            user_id=user_id,
            rating=rating,
            comment=comment,
            request_id=request_id,
        )

    async def create_session(
        self,
        *,
        agent_id: str,
        caller_uid: str,
        user_role: str,
        subscription: str | None,
        state_overrides: dict[str, Any] | None = None,
        conversation_purpose: str | None = None,
    ) -> dict[str, Any]:
        user_id = str(caller_uid or "").strip()
        if not user_id:
            raise AppException(code="UNAUTHORIZED", detail="Usuario nao autenticado", status_code=401)

        agent = self._get_agent_config(agent_id)
        normalized_agent_id = str(agent.get("id") or agent_id).strip()
        if not self._is_active(agent):
            raise AppException(code="AGENT_INACTIVE", detail="Agente inativo no registry", status_code=400)

        runtime_endpoint = str(agent.get("runtime_endpoint") or "").strip()
        if not runtime_endpoint:
            raise AppException(
                code="AGENT_RUNTIME_ENDPOINT_MISSING",
                detail="Agente sem runtime_endpoint configurado",
                status_code=422,
            )

        initial_state = self._build_user_context(user_id=user_id, agent=agent)
        if state_overrides and isinstance(state_overrides, dict):
            initial_state = self._merge_state(initial_state, state_overrides)

        try:
            result = await self.provider.create_session(
                runtime_endpoint=runtime_endpoint,
                user_id=user_id,
                initial_state=initial_state,
                timeout_seconds=self._resolve_timeout(agent, 30.0),
            )
        except (TransientProviderError, NonTransientProviderError) as exc:
            raise AppException(
                code="AGENT_SESSION_CREATE_FAILED",
                detail=f"Falha ao criar sessao: {exc}",
                status_code=502,
            ) from exc

        session_id = str(result.get("session_id") or result.get("id") or "")
        if not session_id:
            raise AppException(
                code="AGENT_SESSION_CREATE_FAILED",
                detail="Runtime nao retornou session_id",
                status_code=502,
            )

        return {
            "session_id": session_id,
            "agent_id": normalized_agent_id,
            "user_id": user_id,
            "name": str(result.get("name") or "Nova conversa"),
            "created": True,
            "status": "active",
        }

    async def list_sessions(self, *, agent_id: str, caller_uid: str) -> dict[str, Any]:
        user_id = str(caller_uid or "").strip()
        if not user_id:
            raise AppException(code="UNAUTHORIZED", detail="Usuario nao autenticado", status_code=401)

        agent = self._get_agent_config(agent_id)
        normalized_agent_id = str(agent.get("id") or agent_id).strip()
        runtime_endpoint = str(agent.get("runtime_endpoint") or "").strip()
        if not runtime_endpoint:
            raise AppException(
                code="AGENT_RUNTIME_ENDPOINT_MISSING",
                detail="Agente sem runtime_endpoint configurado",
                status_code=422,
            )

        try:
            remote_sessions = await self.provider.list_sessions(
                runtime_endpoint=runtime_endpoint,
                user_id=user_id,
                timeout_seconds=self._resolve_timeout(agent, 30.0),
            )
        except (TransientProviderError, NonTransientProviderError) as exc:
            logger.warning("agent_runtime_list_sessions_error", agent_id=normalized_agent_id, error=str(exc))
            remote_sessions = []

        sessions: list[dict[str, Any]] = []
        for s in remote_sessions:
            if not isinstance(s, dict):
                continue
            session_id = str(s.get("session_id") or s.get("id") or "")
            if not session_id:
                continue
            name = str(s.get("name") or session_id)
            sessions.append(
                {
                    "session_id": session_id,
                    "name": name,
                    "user_id": str(s.get("user_id") or user_id),
                    "last_update_time": s.get("last_update_time"),
                    "status": s.get("status", "active"),
                }
            )

        sessions.sort(
            key=lambda item: float(item.get("last_update_time") or 0),
            reverse=True,
        )

        return {
            "agent_id": normalized_agent_id,
            "user_id": user_id,
            "sessions": sessions,
        }

    async def get_session(self, *, agent_id: str, session_id: str, caller_uid: str) -> dict[str, Any]:
        user_id = str(caller_uid or "").strip()
        if not user_id:
            raise AppException(code="UNAUTHORIZED", detail="Usuario nao autenticado", status_code=401)

        normalized_session_id = str(session_id or "").strip()
        if not normalized_session_id:
            raise AppException(
                code="AGENT_SESSION_NOT_FOUND",
                detail="Sessao do agente nao encontrada",
                status_code=404,
            )

        agent = self._get_agent_config(agent_id)
        normalized_agent_id = str(agent.get("id") or agent_id).strip()
        runtime_endpoint = str(agent.get("runtime_endpoint") or "").strip()
        if not runtime_endpoint:
            raise AppException(
                code="AGENT_RUNTIME_ENDPOINT_MISSING",
                detail="Agente sem runtime_endpoint configurado",
                status_code=422,
            )

        try:
            result = await self.provider.get_session(
                runtime_endpoint=runtime_endpoint,
                session_id=normalized_session_id,
                user_id=user_id,
                timeout_seconds=self._resolve_timeout(agent, 30.0),
            )
        except (TransientProviderError, NonTransientProviderError) as exc:
            raise AppException(
                code="AGENT_SESSION_NOT_FOUND",
                detail="Sessao nao encontrada no runtime",
                status_code=404,
            ) from exc

        return {
            "session_id": normalized_session_id,
            "agent_id": normalized_agent_id,
            "user_id": user_id,
            "events": result.get("events", []),
        }

    def generate_session_title(
        self,
        *,
        agent_id: str,
        session_id: str,
        caller_uid: str,
        user_message: str,
        agent_response: str,
    ) -> dict[str, Any]:
        user_id = str(caller_uid or "").strip()
        if not user_id:
            raise AppException(code="UNAUTHORIZED", detail="Usuario nao autenticado", status_code=401)

        agent = self._get_agent_config(agent_id)
        normalized_agent_id = str(agent.get("id") or agent_id).strip()
        normalized_session_id = str(session_id or "").strip()

        title = self._generate_title_simple(user_message=user_message)

        return {
            "session_id": normalized_session_id,
            "agent_id": normalized_agent_id,
            "name": title,
        }

    @staticmethod
    def _generate_title_simple(*, user_message: str) -> str:
        fallback = str(user_message or "").strip()[:60]
        return fallback or "Nova conversa"

    async def delete_session(self, *, agent_id: str, session_id: str, caller_uid: str) -> dict[str, Any]:
        user_id = str(caller_uid or "").strip()
        if not user_id:
            raise AppException(code="UNAUTHORIZED", detail="Usuario nao autenticado", status_code=401)

        normalized_session_id = str(session_id or "").strip()
        if not normalized_session_id:
            raise AppException(
                code="AGENT_SESSION_NOT_FOUND",
                detail="Sessao do agente nao encontrada",
                status_code=404,
            )

        agent = self._get_agent_config(agent_id)
        normalized_agent_id = str(agent.get("id") or agent_id).strip()
        runtime_endpoint = str(agent.get("runtime_endpoint") or "").strip()
        if not runtime_endpoint:
            raise AppException(
                code="AGENT_RUNTIME_ENDPOINT_MISSING",
                detail="Agente sem runtime_endpoint configurado",
                status_code=422,
            )

        try:
            await self.provider.delete_session(
                runtime_endpoint=runtime_endpoint,
                session_id=normalized_session_id,
                user_id=user_id,
                timeout_seconds=self._resolve_timeout(agent, 30.0),
            )
        except (TransientProviderError, NonTransientProviderError) as exc:
            raise AppException(
                code="AGENT_SESSION_DELETE_FAILED",
                detail=f"Falha ao excluir sessao: {exc}",
                status_code=502,
            ) from exc

        return {
            "session_id": normalized_session_id,
            "agent_id": normalized_agent_id,
            "user_id": user_id,
            "deleted": True,
        }

    @staticmethod
    def _ensure_required_session_state(
        *,
        session_state: dict[str, Any],
        fallback_user_id: str,
    ) -> dict[str, Any]:
        state = dict(session_state or {})
        defaults = {
            "userName": fallback_user_id or "trader",
            "investmentProfile": "equilibrado",
            "investmentMode": "medio_prazo",
            "experienceYears": "0_1",
            "riskToleranceLevel": "medio",
            "marketKnowledge": "basico",
        }
        for key, default_value in defaults.items():
            current = state.get(key)
            if current is None or (isinstance(current, str) and not current.strip()):
                state[key] = default_value
        return state
