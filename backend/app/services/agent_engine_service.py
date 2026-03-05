from __future__ import annotations

from collections import deque
from datetime import datetime, timezone
from time import perf_counter
from typing import Any
from urllib.parse import urlparse
from uuid import uuid4

import httpx
import structlog
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

logger = structlog.get_logger()


class AgentEngineUnavailableError(Exception):
    """Raised when Agent Engine is unavailable after retry/circuit checks."""


class CircuitOpenError(AgentEngineUnavailableError):
    """Raised when circuit breaker is open and calls are short-circuited."""


class _CircuitBreaker:
    def __init__(self, failure_threshold: int = 3):
        self.failure_threshold = failure_threshold
        self._recent_results: deque[bool] = deque(maxlen=failure_threshold)

    def allow(self) -> bool:
        if len(self._recent_results) < self.failure_threshold:
            return True
        return any(self._recent_results)

    def mark_success(self) -> None:
        self._recent_results.append(True)

    def mark_failure(self) -> None:
        self._recent_results.append(False)


_circuit = _CircuitBreaker(failure_threshold=3)
_google_token_cache: str | None = None
_google_token_expiry_ts: float = 0.0


def _timeout_for_agent(agent_name: str) -> float:
    name = agent_name.lower()
    if "execucao" in name:
        return 8.0
    if "fluxo" in name:
        return 6.0
    return 5.0


def _build_sessions_endpoint(query_endpoint: str) -> str:
    endpoint = query_endpoint.strip()
    if endpoint.endswith(":query"):
        return endpoint[: -len(":query")] + "/sessions"
    if endpoint.endswith(":streamQuery"):
        return endpoint[: -len(":streamQuery")] + "/sessions"
    parsed = urlparse(endpoint)
    if parsed.scheme and parsed.netloc:
        return f"{endpoint.rstrip('/')}/sessions"
    raise AgentEngineUnavailableError("Invalid Agent Engine endpoint")


def _is_stream_query_endpoint(endpoint: str) -> bool:
    return endpoint.strip().endswith(":streamQuery")


async def _get_google_access_token() -> str | None:
    global _google_token_cache, _google_token_expiry_ts
    now_ts = datetime.now(timezone.utc).timestamp()
    if _google_token_cache and now_ts < _google_token_expiry_ts - 30:
        return _google_token_cache

    metadata_url = (
        "http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/token"
    )
    try:
        async with httpx.AsyncClient(timeout=1.5) as client:
            response = await client.get(
                metadata_url,
                headers={"Metadata-Flavor": "Google"},
            )
            response.raise_for_status()
            payload = response.json()
            token = payload.get("access_token")
            expires_in = int(payload.get("expires_in", 0))
            if token and expires_in > 0:
                _google_token_cache = token
                _google_token_expiry_ts = now_ts + expires_in
                return token
    except Exception:
        return None
    return None


def _extract_message(payload: dict[str, Any]) -> str:
    if isinstance(payload.get("message"), str):
        return payload["message"]
    nested_input = payload.get("input")
    if isinstance(nested_input, dict) and isinstance(nested_input.get("message"), str):
        return nested_input["message"]
    return ""


def _build_request_body(
    *,
    endpoint: str,
    agent_name: str,
    payload: dict[str, Any],
    session_id: str | None = None,
    user_id: str | None = None,
    state: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if _is_stream_query_endpoint(endpoint):
        message = _extract_message(payload)
        input_payload: dict[str, Any] = {
            "user_id": user_id or "unknown",
            "message": message,
        }
        if session_id:
            input_payload["session_id"] = session_id
        return {
            "class_method": "async_stream_query",
            "input": input_payload,
        }

    if endpoint.rstrip().endswith(":query"):
        # Reasoning Engine `:query` expects request payload; keep passthrough if caller already provides envelope.
        if "input" in payload or "classMethod" in payload or "class_method" in payload:
            return payload
        return {"input": payload}
    return {"agent": agent_name, "payload": payload}


async def _build_headers(*, endpoint: str, auth_token: str | None) -> dict[str, str]:
    headers = {"Content-Type": "application/json"}
    if auth_token:
        headers["Authorization"] = f"Bearer {auth_token}"
        return headers

    if "googleapis.com" in endpoint:
        token = await _get_google_access_token()
        if token:
            headers["Authorization"] = f"Bearer {token}"
    return headers


async def create_agent_session(
    *,
    endpoint: str,
    user_id: str,
    state: dict[str, Any],
    auth_token: str | None = None,
) -> dict[str, str]:
    # Temporary mode for ADK streamQuery agents:
    # session lifecycle is expected to be managed inside the agent runner.
    if _is_stream_query_endpoint(endpoint):
        session_id = f"sess-{uuid4().hex}"
        return {
            "sessionId": session_id,
            "sessionName": f"local/{user_id}/{session_id}",
        }

    sessions_endpoint = _build_sessions_endpoint(endpoint)
    headers = await _build_headers(endpoint=sessions_endpoint, auth_token=auth_token)
    body = {"userId": str(user_id), "sessionState": state}
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            response = await client.post(sessions_endpoint, headers=headers, json=body)
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, dict):
                raise AgentEngineUnavailableError("Invalid session response")
            name = payload.get("name")
            if isinstance(name, str) and "/sessions/" in name:
                session_id = name.rsplit("/", 1)[-1]
                return {"sessionId": session_id, "sessionName": name}

            session_obj = payload.get("session")
            if isinstance(session_obj, dict):
                nested_name = session_obj.get("name")
                if isinstance(nested_name, str) and "/sessions/" in nested_name:
                    session_id = nested_name.rsplit("/", 1)[-1]
                    return {"sessionId": session_id, "sessionName": nested_name}
                nested_id = session_obj.get("id")
                if nested_id is not None:
                    return {
                        "sessionId": str(nested_id),
                        "sessionName": nested_name if isinstance(nested_name, str) and nested_name else f"{sessions_endpoint}/{nested_id}",
                    }

            # Fallback apenas para formatos explicitamente nomeados como sessao.
            raw_id = payload.get("sessionId")
            if raw_id is not None:
                return {
                    "sessionId": str(raw_id),
                    "sessionName": name if isinstance(name, str) and name else f"{sessions_endpoint}/{raw_id}",
                }
            raise AgentEngineUnavailableError(
                f"Agent Engine session id missing (keys={list(payload.keys())})"
            )
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code if exc.response is not None else "unknown"
        raise AgentEngineUnavailableError(
            f"Agent Engine session creation failed with status {status}"
        ) from exc
    except httpx.HTTPError as exc:
        raise AgentEngineUnavailableError("Agent Engine session creation failed") from exc


@retry(
    reraise=True,
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=0.2, min=0.2, max=2),
    retry=retry_if_exception_type((httpx.HTTPError, AgentEngineUnavailableError)),
)
async def _invoke_agent_engine_with_endpoint(
    *,
    agent_name: str,
    payload: dict[str, Any],
    endpoint: str,
    auth_token: str | None = None,
    timeout_seconds: float | None = None,
    session_id: str | None = None,
    user_id: str | None = None,
    state: dict[str, Any] | None = None,
) -> dict[str, Any]:
    timeout = timeout_seconds if timeout_seconds is not None else _timeout_for_agent(agent_name)
    clean_endpoint = endpoint.strip()
    if not clean_endpoint:
        raise AgentEngineUnavailableError("Agent endpoint is empty")
    headers = await _build_headers(endpoint=clean_endpoint, auth_token=auth_token)
    body = _build_request_body(
        endpoint=clean_endpoint,
        agent_name=agent_name,
        payload=payload,
        session_id=session_id,
        user_id=user_id,
        state=state,
    )

    async with httpx.AsyncClient(timeout=timeout) as client:
        response = await client.post(
            clean_endpoint,
            headers=headers,
            json=body,
        )
        response.raise_for_status()
        body = response.json()
        if not isinstance(body, dict):
            raise AgentEngineUnavailableError("Invalid Agent Engine response")
        return body


async def invoke_agent(
    *,
    agent_name: str,
    payload: dict[str, Any],
    endpoint: str,
    auth_token: str | None = None,
    timeout_seconds: float | None = None,
    session_id: str | None = None,
    user_id: str | None = None,
    state: dict[str, Any] | None = None,
) -> dict[str, Any]:
    started = perf_counter()

    if not _circuit.allow():
        logger.warning("agent_invoke_circuit_open", agent=agent_name)
        raise CircuitOpenError("Agent Engine temporarily unavailable")

    try:
        payload_with_context: dict[str, Any] = dict(payload)
        if not _is_stream_query_endpoint(endpoint):
            if session_id:
                payload_with_context["sessionId"] = session_id
            if state:
                payload_with_context["state"] = state
        response = await _invoke_agent_engine_with_endpoint(
            agent_name=agent_name,
            payload=payload_with_context,
            endpoint=endpoint,
            auth_token=auth_token,
            timeout_seconds=timeout_seconds,
            session_id=session_id,
            user_id=user_id,
            state=state,
        )
        _circuit.mark_success()
        duration_ms = round((perf_counter() - started) * 1000, 2)
        logger.info(
            "agent_invoke_success",
            agent=agent_name,
            input_payload=payload,
            output_payload=response,
            latency_ms=duration_ms,
            status="success",
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
        return response
    except CircuitOpenError:
        _circuit.mark_failure()
        raise
    except Exception as exc:
        _circuit.mark_failure()
        duration_ms = round((perf_counter() - started) * 1000, 2)
        logger.warning(
            "agent_invoke_failed",
            agent=agent_name,
            input_payload=payload,
            latency_ms=duration_ms,
            status="failed",
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
        if isinstance(exc, AgentEngineUnavailableError):
            raise
        if isinstance(exc, httpx.HTTPStatusError):
            status = exc.response.status_code if exc.response is not None else "unknown"
            raise AgentEngineUnavailableError(
                f"Agent Engine invoke failed with status {status}"
            ) from exc
        if isinstance(exc, httpx.HTTPError):
            raise AgentEngineUnavailableError("Agent Engine invoke failed") from exc
        raise
