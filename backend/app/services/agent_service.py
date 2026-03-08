from __future__ import annotations

import asyncio
import hashlib
import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from importlib import import_module
from time import perf_counter
from typing import Any
from uuid import uuid4

import structlog
from firebase_admin import firestore

from app.core.config import get_settings
from app.core.exceptions import AppException
from app.core.firebase import get_firebase_app
from app.services.audit_service import AuditService

logger = structlog.get_logger("agent_engine")


class _TransientAgentEngineError(Exception):
    """Error class used to trigger retry/circuit-breaker path."""


@dataclass(slots=True)
class _CircuitBreakerState:
    failure_count: int = 0
    open_until: datetime | None = None


class AgentService:
    def __init__(self, db_client=None) -> None:
        self.db = db_client or firestore.client(app=get_firebase_app())
        self.settings = get_settings()
        self._breaker_by_agent: dict[str, _CircuitBreakerState] = {}
        self.audit_service = AuditService(db_client=self.db)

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

    @staticmethod
    def _to_json_safe(value: Any) -> Any:
        if value is None or isinstance(value, (str, int, float, bool)):
            return value
        if isinstance(value, (bytes, bytearray)):
            import base64
            return base64.b64encode(value).decode("ascii")
        if isinstance(value, dict):
            return {str(k): AgentService._to_json_safe(v) for k, v in value.items()}
        if isinstance(value, (list, tuple, set)):
            return [AgentService._to_json_safe(item) for item in value]
        if hasattr(value, "model_dump") and callable(value.model_dump):
            try:
                return AgentService._to_json_safe(value.model_dump())
            except Exception:
                return str(value)
        if hasattr(value, "__dict__"):
            try:
                return AgentService._to_json_safe(vars(value))
            except Exception:
                return str(value)
        try:
            json.dumps(value)
            return value
        except Exception:
            return str(value)

    def _get_agent_config(self, agent_id: str) -> dict[str, Any]:
        normalized_id = str(agent_id or "").strip()
        if not normalized_id:
            raise AppException(code="AGENT_NOT_FOUND", detail="Agente nao encontrado", status_code=404)

        snapshot = self.db.collection("agent_configs").document(normalized_id).get()
        if not getattr(snapshot, "exists", False):
            raise AppException(code="AGENT_NOT_FOUND", detail="Agente nao encontrado", status_code=404)

        payload = snapshot.to_dict() if hasattr(snapshot, "to_dict") else {}
        if not isinstance(payload, dict):
            payload = {}
        payload.setdefault("id", normalized_id)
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

        threshold = max(1, int(self.settings.agent_engine_circuit_breaker_failure_threshold))
        if state.failure_count >= threshold:
            cooldown = max(1, int(self.settings.agent_engine_circuit_breaker_cooldown_seconds))
            state.open_until = self._now() + timedelta(seconds=cooldown)
            logger.warning(
                "agent_engine_circuit_opened",
                agent_id=agent_id,
                failure_count=state.failure_count,
                open_until=state.open_until.isoformat(),
            )
        self._breaker_by_agent[agent_id] = state

    @staticmethod
    def _is_transient_exception(exc: Exception) -> bool:
        if isinstance(exc, (TimeoutError, ConnectionError, _TransientAgentEngineError)):
            return True

        message = str(exc).lower()
        keywords = ("timeout", "deadline", "temporarily unavailable", "service unavailable", "connection")
        if any(keyword in message for keyword in keywords):
            return True

        try:
            api_exceptions = import_module("google.api_core.exceptions")
            transient_types = (
                api_exceptions.DeadlineExceeded,
                api_exceptions.ServiceUnavailable,
                api_exceptions.TooManyRequests,
            )
            return isinstance(exc, transient_types)
        except Exception:
            return False

    async def _stream_query_adk(
        self,
        *,
        adk_app: Any,
        user_id: str,
        message: str | Any,
        session_id: str | None,
        session_state: dict[str, Any] | None,
        timeout_seconds: float,
    ) -> list[dict[str, Any]]:
        async def _collect() -> list[dict[str, Any]]:
            events: list[dict[str, Any]] = []
            query_call = getattr(adk_app, "async_stream_query", None)
            if query_call is None:
                raise AppException(
                    code="AGENT_ENGINE_METHOD_UNAVAILABLE",
                    detail="Metodo async_stream_query nao disponivel no Agent Engine",
                    status_code=500,
                )

            effective_remote_session_id = session_id
            create_session_call = getattr(adk_app, "async_create_session", None)
            if (
                not effective_remote_session_id
                and callable(create_session_call)
                and isinstance(session_state, dict)
                and session_state
            ):
                try:
                    created_session = await create_session_call(user_id=user_id, state=session_state)
                    extracted_session_id = self._extract_remote_session_id(created_session)
                    if extracted_session_id:
                        effective_remote_session_id = extracted_session_id
                except Exception:
                    # Continue with provided session id (or without one) if remote session creation fails.
                    pass

            try:
                iterator = query_call(user_id=user_id, message=message, session_id=effective_remote_session_id)
            except TypeError:
                try:
                    iterator = query_call(user_id=user_id, input=message, session_id=effective_remote_session_id)
                except TypeError:
                    try:
                        iterator = query_call(user_id=user_id, message=message)
                    except TypeError:
                        iterator = query_call(user_id, message)

            async for event in iterator:
                if isinstance(event, dict):
                    events.append(event)
                else:
                    events.append({"event": str(event)})

                # Bound payload size for API response/logging.
                if len(events) >= 30:
                    break
            return events

        return await asyncio.wait_for(_collect(), timeout=timeout_seconds)

    async def _stream_query_with_fallback(
        self,
        *,
        adk_app: Any,
        user_id: str,
        message: str | Any,
        session_id: str | None,
        session_state: dict[str, Any] | None,
        timeout_seconds: float,
    ) -> list[dict[str, Any]]:
        events = await self._stream_query_adk(
            adk_app=adk_app,
            user_id=user_id,
            message=message,
            session_id=session_id,
            session_state=session_state,
            timeout_seconds=timeout_seconds,
        )

        if session_id and self._contains_session_not_found(events):
            logger.info(
                "agent_engine_session_not_found_retry_without_session",
                user_id=user_id,
                session_id=session_id,
            )
            return await self._stream_query_adk(
                adk_app=adk_app,
                user_id=user_id,
                message=message,
                session_id=None,
                session_state=session_state,
                timeout_seconds=timeout_seconds,
            )
        return events

    @staticmethod
    def _contains_session_not_found(events: list[dict[str, Any]]) -> bool:
        for event in events:
            if not isinstance(event, dict):
                continue
            code = event.get("code")
            message = str(event.get("message") or "").lower()
            if code == 498 and "session not found" in message:
                return True
            if "session not found" in message:
                return True
        return False

    async def _call_agent_engine(
        self,
        *,
        endpoint: str,
        user_input: str,
        session_id: str | None,
        session_state: dict[str, Any] | None,
        timeout_seconds: float,
        caller_uid: str | None,
        image_base64: str | None = None,
    ) -> dict[str, Any]:
        try:
            vertexai = import_module("vertexai")
        except Exception as exc:
            raise AppException(
                code="AGENT_ENGINE_SDK_MISSING",
                detail=f"SDK do Agent Engine nao esta disponivel no ambiente: {exc}",
                status_code=500,
            ) from exc

        endpoint_project, endpoint_location = self._parse_endpoint_parts(endpoint)
        project_id = self.settings.agent_engine_project_id or self.settings.firebase_project_id or endpoint_project
        if not project_id:
            raise AppException(
                code="AGENT_ENGINE_CONFIG_INVALID",
                detail="agent_engine_project_id nao configurado",
                status_code=500,
            )

        location = self.settings.agent_engine_location or endpoint_location or "us-central1"
        client = vertexai.Client(project=project_id, location=location)
        try:
            adk_app = client.agent_engines.get(name=endpoint)
        except TypeError:
            adk_app = client.agent_engines.get(resource_name=endpoint)

        user_id = (caller_uid or "anonymous").strip()[:128] or "anonymous"

        # Build multimodal message when image is provided
        effective_message: str | Any = user_input
        if image_base64:
            try:
                import base64
                genai_types = import_module("google.genai.types")
                image_bytes = base64.b64decode(image_base64)
                effective_message = genai_types.Content(
                    role="user",
                    parts=[
                        genai_types.Part.from_bytes(data=image_bytes, mime_type="image/png"),
                        genai_types.Part.from_text(text=user_input),
                    ],
                )
            except Exception:
                # Fallback to text-only if Content building fails
                logger.warning("image_content_build_failed", user_id=user_id)

        try:
            events = await self._stream_query_with_fallback(
                adk_app=adk_app,
                user_id=user_id,
                message=effective_message,
                session_id=session_id,
                session_state=session_state,
                timeout_seconds=timeout_seconds,
            )
        except TimeoutError as exc:
            raise _TransientAgentEngineError("stream query timeout") from exc
        except AppException:
            raise
        except Exception as exc:
            raise _TransientAgentEngineError(str(exc)) from exc
        finally:
            aclose = getattr(client, "aclose", None) or getattr(client, "close", None)
            if callable(aclose):
                try:
                    result = aclose()
                    if asyncio.iscoroutine(result):
                        await result
                except Exception:
                    pass

        return self._to_json_safe({"events": events})

    async def _invoke_once(
        self,
        *,
        agent_id: str,
        endpoint: str,
        user_input: str,
        session_id: str | None,
        session_state: dict[str, Any] | None,
        timeout_seconds: float,
        request_id: str | None,
        caller_uid: str | None,
        attempt: int,
        image_base64: str | None = None,
    ) -> dict[str, Any]:
        started_at = perf_counter()
        try:
            payload = await self._call_agent_engine(
                endpoint=endpoint,
                user_input=user_input,
                session_id=session_id,
                session_state=session_state,
                timeout_seconds=timeout_seconds,
                caller_uid=caller_uid,
                image_base64=image_base64,
            )
            duration_ms = int((perf_counter() - started_at) * 1000)
            logger.info(
                "agent_engine_call_success",
                request_id=request_id,
                agent_id=agent_id,
                status="success",
                attempt=attempt,
                duration_ms=duration_ms,
                timeout_seconds=timeout_seconds,
            )
            return payload
        except AppException:
            raise
        except Exception as exc:
            duration_ms = int((perf_counter() - started_at) * 1000)
            logger.warning(
                "agent_engine_call_failure",
                request_id=request_id,
                agent_id=agent_id,
                status="error",
                attempt=attempt,
                duration_ms=duration_ms,
                timeout_seconds=timeout_seconds,
                error=str(exc),
            )
            if self._is_transient_exception(exc):
                raise _TransientAgentEngineError(str(exc)) from exc
            raise AppException(
                code="AGENT_ENGINE_ERROR",
                detail="Falha ao processar solicitacao do agente",
                status_code=502,
            ) from exc

    async def _invoke_with_retry(
        self,
        *,
        agent_id: str,
        endpoint: str,
        user_input: str,
        session_id: str | None,
        session_state: dict[str, Any] | None,
        timeout_seconds: float,
        request_id: str | None,
        caller_uid: str | None,
        image_base64: str | None = None,
    ) -> dict[str, Any]:
        attempts = max(1, int(self.settings.agent_engine_retry_attempts))
        min_wait = max(0.1, float(self.settings.agent_engine_backoff_min_seconds))
        max_wait = max(min_wait, float(self.settings.agent_engine_backoff_max_seconds))

        last_exc: Exception | None = None
        for attempt in range(1, attempts + 1):
            try:
                return await self._invoke_once(
                    agent_id=agent_id,
                    endpoint=endpoint,
                    user_input=user_input,
                    session_id=session_id,
                    session_state=session_state,
                    timeout_seconds=timeout_seconds,
                    request_id=request_id,
                    caller_uid=caller_uid,
                    attempt=attempt,
                    image_base64=image_base64,
                )
            except _TransientAgentEngineError as transient_exc:
                last_exc = transient_exc
                if attempt >= attempts:
                    break
                await asyncio.sleep(min(max_wait, min_wait * (2 ** (attempt - 1))))
                continue

        if isinstance(last_exc, AppException):
            raise last_exc from last_exc
        raise _TransientAgentEngineError(
            str(last_exc) if last_exc else "Agent engine unavailable"
        ) from last_exc

    async def invoke_agent(
        self,
        *,
        agent_id: str,
        user_input: str,
        session_id: str | None = None,
        request_id: str | None = None,
        caller_uid: str | None = None,
        image_base64: str | None = None,
    ) -> dict[str, Any]:
        agent = self._get_agent_config(agent_id)
        normalized_agent_id = str(agent.get("id") or agent_id).strip()

        if not self._is_active(agent):
            raise AppException(
                code="AGENT_INACTIVE",
                detail="Agente inativo no registry",
                status_code=409,
            )

        endpoint = str(agent.get("engine_endpoint") or "").strip()
        if not endpoint:
            raise AppException(
                code="AGENT_ENGINE_ENDPOINT_MISSING",
                detail="Agente sem engine_endpoint configurado",
                status_code=422,
            )

        if self._is_circuit_open(normalized_agent_id):
            raise AppException(
                code="AGENT_ENGINE_UNAVAILABLE",
                detail="Agente temporariamente indisponivel",
                status_code=503,
            )

        timeout_seconds = self._resolve_timeout(agent, self.settings.agent_engine_timeout_seconds)
        normalized_input = str(user_input or "").strip()
        if not normalized_input and not image_base64:
            normalized_input = "Ola"
        effective_session_id = session_id
        effective_user_id = (caller_uid or "anonymous").strip() or "anonymous"

        # Build user context state from profile (not Firestore session)
        effective_session_state: dict[str, Any] | None = None
        if caller_uid and normalized_input.lower() != "ping":
            user_profile = self._load_user_profile(user_id=effective_user_id)
            session_state = {
                "userName": user_profile.get("user_name")
                or user_profile.get("display_name")
                or user_profile.get("name")
                or user_profile.get("email")
                or effective_user_id,
                "investmentProfile": user_profile.get("investment_profile"),
                "investmentMode": user_profile.get("investment_mode"),
                "experienceYears": user_profile.get("experience_years"),
                "riskToleranceLevel": user_profile.get("risk_tolerance_level"),
                "marketKnowledge": user_profile.get("market_knowledge"),
                "agentId": normalized_agent_id,
                "agentType": agent.get("type"),
                "agentMarkets": agent.get("markets") if isinstance(agent.get("markets"), list) else [],
                "userId": effective_user_id,
            }
            normalized_input = self._compose_input_with_state(
                user_input=normalized_input,
                session_state=session_state,
            )
            effective_session_state = session_state

        started_at = perf_counter()
        try:
            result = await self._invoke_with_retry(
                agent_id=normalized_agent_id,
                endpoint=endpoint,
                user_input=normalized_input,
                session_id=effective_session_id,
                session_state=effective_session_state,
                timeout_seconds=timeout_seconds,
                request_id=request_id,
                caller_uid=caller_uid,
                image_base64=image_base64,
            )
        except _TransientAgentEngineError as exc:
            self._record_failure_and_maybe_open(normalized_agent_id)
            logger.warning(
                "agent_engine_unavailable",
                request_id=request_id,
                agent_id=normalized_agent_id,
                caller_uid=caller_uid,
                error=str(exc),
            )
            raise AppException(
                code="AGENT_ENGINE_UNAVAILABLE",
                detail="Agente temporariamente indisponivel",
                status_code=503,
            ) from exc

        self._record_success(normalized_agent_id)
        return {
            "agent_id": normalized_agent_id,
            "status": "success",
            "duration_ms": int((perf_counter() - started_at) * 1000),
            "result": result,
            "session_id": effective_session_id,
        }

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

    @staticmethod
    def _parse_endpoint_parts(endpoint: str) -> tuple[str | None, str | None]:
        pattern = r"^projects/(?P<project>[^/]+)/locations/(?P<location>[^/]+)/reasoningEngines/(?P<id>[^/]+)$"
        match = re.match(pattern, endpoint.strip())
        if not match:
            return None, None
        return match.group("project"), match.group("location")

    @staticmethod
    def _session_doc_id(*, user_id: str, agent_id: str) -> str:
        normalized_user = str(user_id or "").strip().replace("/", "_")
        normalized_agent = str(agent_id or "").strip().replace("/", "_")
        return f"{normalized_user}__{normalized_agent}"

    @staticmethod
    def _new_session_doc_id(*, user_id: str, agent_id: str) -> str:
        normalized_user = str(user_id or "").strip().replace("/", "_")
        normalized_agent = str(agent_id or "").strip().replace("/", "_")
        return f"{normalized_user}__{normalized_agent}__{uuid4().hex[:12]}"

    @staticmethod
    def _normalize_conversation_purpose(value: str | None) -> str:
        purpose = str(value or "").strip()
        if not purpose:
            return "Sentido da conversa"
        return purpose[:120]

    @staticmethod
    def _remote_session_id(local_session_id: str | None) -> str | None:
        if not local_session_id:
            return None
        normalized = str(local_session_id).strip()
        if not normalized:
            return None
        digest = hashlib.sha1(normalized.encode("utf-8")).hexdigest()
        return f"s-{digest}"

    @staticmethod
    def _extract_remote_session_id(created_session: Any) -> str | None:
        if created_session is None:
            return None
        if isinstance(created_session, dict):
            for key in ("session_id", "id", "name"):
                value = created_session.get(key)
                if isinstance(value, str) and value.strip():
                    return value.strip()
            return None

        for attr in ("session_id", "id", "name"):
            value = getattr(created_session, attr, None)
            if isinstance(value, str) and value.strip():
                return value.strip()
        return None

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
            raise AppException(code="AGENT_INACTIVE", detail="Agente inativo no registry", status_code=409)

        endpoint = str(agent.get("engine_endpoint") or "").strip()
        if not endpoint:
            raise AppException(
                code="AGENT_ENGINE_ENDPOINT_MISSING",
                detail="Agente sem engine_endpoint configurado",
                status_code=422,
            )

        try:
            vertexai = import_module("vertexai")
        except Exception as exc:
            raise AppException(
                code="AGENT_ENGINE_SDK_MISSING",
                detail=f"SDK do Agent Engine nao esta disponivel no ambiente: {exc}",
                status_code=500,
            ) from exc

        endpoint_project, endpoint_location = self._parse_endpoint_parts(endpoint)
        project_id = self.settings.agent_engine_project_id or self.settings.firebase_project_id or endpoint_project
        location = self.settings.agent_engine_location or endpoint_location or "us-central1"
        client = vertexai.Client(project=project_id, location=location)

        try:
            try:
                adk_app = client.agent_engines.get(name=endpoint)
            except TypeError:
                adk_app = client.agent_engines.get(resource_name=endpoint)

            # Build initial session state with user profile so agent context
            # variables (e.g. userName) are available from the first interaction.
            user_profile = self._load_user_profile(user_id=user_id)
            initial_state = {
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
                "agentId": normalized_agent_id,
                "agentType": agent.get("type"),
                "agentMarkets": agent.get("markets") if isinstance(agent.get("markets"), list) else [],
                "userId": user_id,
            }
            if state_overrides and isinstance(state_overrides, dict):
                initial_state.update(state_overrides)

            created = await adk_app.async_create_session(user_id=user_id, state=initial_state)

            if isinstance(created, dict):
                session_id = str(created.get("id") or created.get("session_id") or "")
            else:
                session_id = str(getattr(created, "id", "") or getattr(created, "session_id", "") or "")

            if not session_id:
                raise AppException(
                    code="AGENT_SESSION_CREATE_FAILED",
                    detail="Agent Engine nao retornou session_id",
                    status_code=502,
                )
        finally:
            aclose = getattr(client, "aclose", None) or getattr(client, "close", None)
            if callable(aclose):
                try:
                    result = aclose()
                    if asyncio.iscoroutine(result):
                        await result
                except Exception:
                    pass

        return {
            "session_id": session_id,
            "agent_id": normalized_agent_id,
            "user_id": user_id,
            "name": "Nova conversa",
            "created": True,
            "status": "active",
        }

    async def list_sessions(self, *, agent_id: str, caller_uid: str) -> dict[str, Any]:
        user_id = str(caller_uid or "").strip()
        if not user_id:
            raise AppException(code="UNAUTHORIZED", detail="Usuario nao autenticado", status_code=401)

        agent = self._get_agent_config(agent_id)
        normalized_agent_id = str(agent.get("id") or agent_id).strip()
        endpoint = str(agent.get("engine_endpoint") or "").strip()
        if not endpoint:
            raise AppException(
                code="AGENT_ENGINE_ENDPOINT_MISSING",
                detail="Agente sem engine_endpoint configurado",
                status_code=422,
            )

        try:
            vertexai = import_module("vertexai")
        except Exception as exc:
            raise AppException(
                code="AGENT_ENGINE_SDK_MISSING",
                detail=f"SDK do Agent Engine nao esta disponivel no ambiente: {exc}",
                status_code=500,
            ) from exc

        endpoint_project, endpoint_location = self._parse_endpoint_parts(endpoint)
        project_id = self.settings.agent_engine_project_id or self.settings.firebase_project_id or endpoint_project
        if not project_id:
            raise AppException(
                code="AGENT_ENGINE_CONFIG_INVALID",
                detail="agent_engine_project_id nao configurado",
                status_code=500,
            )

        location = self.settings.agent_engine_location or endpoint_location or "us-central1"
        client = vertexai.Client(project=project_id, location=location)
        try:
            try:
                adk_app = client.agent_engines.get(name=endpoint)
            except TypeError:
                adk_app = client.agent_engines.get(resource_name=endpoint)

            response = await adk_app.async_list_sessions(user_id=user_id)

            if isinstance(response, dict):
                remote_sessions = response.get("sessions", [])
            elif hasattr(response, "sessions"):
                remote_sessions = response.sessions
            else:
                remote_sessions = []

            if not isinstance(remote_sessions, list):
                remote_sessions = list(remote_sessions) if remote_sessions else []

            logger.info(
                "agent_engine_list_sessions",
                user_id=user_id,
                agent_id=normalized_agent_id,
                count=len(remote_sessions),
            )

            sessions: list[dict[str, Any]] = []
            for s in remote_sessions:
                if isinstance(s, dict):
                    session_id = str(s.get("id") or s.get("session_id") or "")
                    s_user_id = str(s.get("userId") or s.get("user_id") or "")
                    last_update = s.get("last_update_time") or s.get("updateTime")
                    state = s.get("state") or {}
                else:
                    session_id = str(getattr(s, "id", "") or getattr(s, "session_id", "") or "")
                    s_user_id = str(getattr(s, "userId", "") or getattr(s, "user_id", "") or "")
                    last_update = getattr(s, "last_update_time", None) or getattr(s, "updateTime", None)
                    state = getattr(s, "state", None) or {}

                if not session_id:
                    continue

                name = ""
                if isinstance(state, dict):
                    name = str(state.get("session_name") or state.get("name") or "").strip()
                if not name:
                    name = session_id

                sessions.append(
                    {
                        "session_id": session_id,
                        "name": name,
                        "user_id": s_user_id,
                        "last_update_time": last_update,
                        "status": "active",
                    }
                )

            sessions.sort(
                key=lambda item: float(item.get("last_update_time") or 0),
                reverse=True,
            )
        finally:
            aclose = getattr(client, "aclose", None) or getattr(client, "close", None)
            if callable(aclose):
                try:
                    result = aclose()
                    if asyncio.iscoroutine(result):
                        await result
                except Exception:
                    pass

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
        endpoint = str(agent.get("engine_endpoint") or "").strip()
        if not endpoint:
            raise AppException(
                code="AGENT_ENGINE_ENDPOINT_MISSING",
                detail="Agente sem engine_endpoint configurado",
                status_code=422,
            )

        try:
            vertexai = import_module("vertexai")
        except Exception as exc:
            raise AppException(
                code="AGENT_ENGINE_SDK_MISSING",
                detail=f"SDK do Agent Engine nao esta disponivel no ambiente: {exc}",
                status_code=500,
            ) from exc

        endpoint_project, endpoint_location = self._parse_endpoint_parts(endpoint)
        project_id = self.settings.agent_engine_project_id or self.settings.firebase_project_id or endpoint_project
        location = self.settings.agent_engine_location or endpoint_location or "us-central1"
        client = vertexai.Client(project=project_id, location=location)

        try:
            try:
                adk_app = client.agent_engines.get(name=endpoint)
            except TypeError:
                adk_app = client.agent_engines.get(resource_name=endpoint)

            session = await adk_app.async_get_session(user_id=user_id, session_id=normalized_session_id)

            if isinstance(session, dict):
                events = session.get("events", [])
            else:
                events = getattr(session, "events", []) or []

            serializable_events = self._to_json_safe(events) if events else []
        except Exception as exc:
            logger.warning("agent_engine_get_session_error", session_id=normalized_session_id, error=str(exc))
            raise AppException(
                code="AGENT_SESSION_NOT_FOUND",
                detail="Sessao nao encontrada no Agent Engine",
                status_code=404,
            ) from exc
        finally:
            aclose = getattr(client, "aclose", None) or getattr(client, "close", None)
            if callable(aclose):
                try:
                    result = aclose()
                    if asyncio.iscoroutine(result):
                        await result
                except Exception:
                    pass

        return {
            "session_id": normalized_session_id,
            "agent_id": normalized_agent_id,
            "user_id": user_id,
            "events": serializable_events,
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

        title = self._generate_title_via_llm(user_message=user_message, agent_response=agent_response)

        return {
            "session_id": normalized_session_id,
            "agent_id": normalized_agent_id,
            "name": title,
        }

    @staticmethod
    def _generate_title_via_llm(*, user_message: str, agent_response: str) -> str:
        settings = get_settings()
        project_id = settings.agent_engine_project_id
        location = settings.agent_engine_location

        try:
            vertexai = import_module("vertexai")
            vertexai.init(project=project_id, location=location)
            generative_models = import_module("vertexai.generative_models")
            model = generative_models.GenerativeModel("gemini-2.0-flash")
            prompt = (
                "Com base na primeira troca de mensagens abaixo, gere um titulo CURTO (maximo 6 palavras) "
                "que resuma o assunto da conversa. Responda SOMENTE com o titulo, sem aspas, sem pontuacao final.\n\n"
                f"Usuario: {user_message[:300]}\n"
                f"Agente: {agent_response[:300]}"
            )
            response = model.generate_content(prompt)
            title = str(response.text or "").strip()
            if title:
                return title[:80]
        except Exception:
            logger.warning("generate_session_title_fallback", exc_info=True)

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
        endpoint = str(agent.get("engine_endpoint") or "").strip()
        if not endpoint:
            raise AppException(
                code="AGENT_ENGINE_ENDPOINT_MISSING",
                detail="Agente sem engine_endpoint configurado",
                status_code=422,
            )

        try:
            vertexai = import_module("vertexai")
        except Exception as exc:
            raise AppException(
                code="AGENT_ENGINE_SDK_MISSING",
                detail=f"SDK do Agent Engine nao esta disponivel no ambiente: {exc}",
                status_code=500,
            ) from exc

        endpoint_project, endpoint_location = self._parse_endpoint_parts(endpoint)
        project_id = self.settings.agent_engine_project_id or self.settings.firebase_project_id or endpoint_project
        location = self.settings.agent_engine_location or endpoint_location or "us-central1"
        client = vertexai.Client(project=project_id, location=location)
        try:
            try:
                adk_app = client.agent_engines.get(name=endpoint)
            except TypeError:
                adk_app = client.agent_engines.get(resource_name=endpoint)

            await adk_app.async_delete_session(user_id=user_id, session_id=normalized_session_id)
        except Exception as exc:
            logger.warning("agent_engine_delete_session_error", session_id=normalized_session_id, error=str(exc))
            raise AppException(
                code="AGENT_SESSION_DELETE_FAILED",
                detail="Falha ao excluir sessao no Agent Engine",
                status_code=502,
            ) from exc
        finally:
            aclose = getattr(client, "aclose", None) or getattr(client, "close", None)
            if callable(aclose):
                try:
                    result = aclose()
                    if asyncio.iscoroutine(result):
                        await result
                except Exception:
                    pass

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
