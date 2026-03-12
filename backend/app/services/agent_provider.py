from __future__ import annotations

import uuid
from typing import Any, Protocol

import httpx
import structlog

logger = structlog.get_logger("agent_runtime")


class TransientProviderError(Exception):
    """Raised on transient errors (timeout, 5xx) to trigger retry/circuit-breaker."""


class NonTransientProviderError(Exception):
    """Raised on non-transient errors (4xx) that should NOT be retried."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.status_code = status_code


class AgentProvider(Protocol):
    """Protocol for agent runtime providers."""

    async def invoke(
        self,
        *,
        runtime_endpoint: str,
        user_input: str,
        session_id: str | None = None,
        metadata: dict[str, Any] | None = None,
        timeout_seconds: float = 120.0,
        request_id: str | None = None,
    ) -> Any: ...

    async def create_session(
        self,
        *,
        runtime_endpoint: str,
        user_id: str,
        initial_state: dict[str, Any] | None = None,
        timeout_seconds: float = 30.0,
    ) -> dict[str, Any]: ...

    async def list_sessions(
        self,
        *,
        runtime_endpoint: str,
        user_id: str,
        timeout_seconds: float = 30.0,
    ) -> list[dict[str, Any]]: ...

    async def get_session(
        self,
        *,
        runtime_endpoint: str,
        session_id: str,
        user_id: str,
        timeout_seconds: float = 30.0,
    ) -> dict[str, Any]: ...

    async def delete_session(
        self,
        *,
        runtime_endpoint: str,
        session_id: str,
        user_id: str,
        timeout_seconds: float = 30.0,
    ) -> None: ...


class CloudRunAgentProvider:
    """Agent provider that speaks the ADK (Agent Development Kit) HTTP protocol on Cloud Run."""

    def __init__(self) -> None:
        self._app_name_cache: dict[str, str] = {}

    def _base_url(self, runtime_endpoint: str) -> str:
        url = runtime_endpoint.rstrip("/")
        if not url:
            raise NonTransientProviderError("runtime_endpoint vazio", status_code=422)
        return url

    async def _discover_app_name(
        self, base_url: str, *, timeout_seconds: float = 10.0
    ) -> str:
        cached = self._app_name_cache.get(base_url)
        if cached:
            return cached

        async with httpx.AsyncClient(timeout=timeout_seconds) as client:
            try:
                response = await client.get(f"{base_url}/list-apps")
            except (httpx.TimeoutException, httpx.ConnectError) as exc:
                raise TransientProviderError(
                    f"Falha ao descobrir appName: {exc}"
                ) from exc

        if response.status_code >= 400:
            raise TransientProviderError(
                f"GET /list-apps retornou {response.status_code}"
            )

        apps = response.json()
        if not isinstance(apps, list) or len(apps) == 0:
            raise NonTransientProviderError(
                "Nenhum app registrado no runtime", status_code=404
            )

        app_name = str(apps[0])
        self._app_name_cache[base_url] = app_name
        logger.info("adk_app_discovered", base_url=base_url, app_name=app_name)
        return app_name

    _SESSION_STATE_KEYS = frozenset({
        "userName",
        "investmentProfile",
        "investmentMode",
        "experienceYears",
        "riskToleranceLevel",
        "marketKnowledge",
        "news",
    })

    @classmethod
    def _extract_session_state(cls, metadata: dict[str, Any] | None) -> dict[str, Any]:
        if not metadata:
            return {}
        return {k: v for k, v in metadata.items() if k in cls._SESSION_STATE_KEYS and v is not None}

    @staticmethod
    def _build_session_body(state: dict[str, Any] | None = None) -> dict[str, Any]:
        """ADK session creation: flat dict with profile fields only."""
        return dict(state) if state else {}

    @staticmethod
    def _build_message_parts(
        user_input: str, metadata: dict[str, Any] | None
    ) -> list[dict[str, Any]]:
        parts: list[dict[str, Any]] = []
        if user_input:
            parts.append({"text": user_input})

        if metadata and metadata.get("image_base64"):
            image_data = metadata["image_base64"]
            mime_type = metadata.get("image_mime_type", "image/png")
            parts.append({
                "inlineData": {"data": image_data, "mimeType": mime_type},
            })

        return parts or [{"text": "ping"}]

    async def invoke(
        self,
        *,
        runtime_endpoint: str,
        user_input: str,
        session_id: str | None = None,
        metadata: dict[str, Any] | None = None,
        timeout_seconds: float = 120.0,
        request_id: str | None = None,
    ) -> Any:
        base = self._base_url(runtime_endpoint)

        # Use app_name from metadata (agent config) or discover via /list-apps
        explicit_app_name = (
            str(metadata["app_name"]) if metadata and metadata.get("app_name") else ""
        )
        app_name = explicit_app_name or await self._discover_app_name(base)

        user_id = "anonymous"
        if metadata and metadata.get("user_id"):
            user_id = str(metadata["user_id"])

        # Deterministic session: one session per user per agent runtime.
        # uuid5 with URL namespace ensures the same user always gets the same
        # session for the same endpoint, avoiding session proliferation.
        effective_session_id = session_id or str(
            uuid.uuid5(uuid.NAMESPACE_URL, f"{base}:{user_id}")
        )
        parts = self._build_message_parts(user_input, metadata)

        headers: dict[str, str] = {}
        if request_id:
            headers["X-Request-ID"] = request_id

        async with httpx.AsyncClient(timeout=timeout_seconds) as client:
            # ADK requires the session to exist before calling /run.
            # Check if session exists (GET); if not (404), create it with state.
            session_url = (
                f"{base}/apps/{app_name}/users/{user_id}"
                f"/sessions/{effective_session_id}"
            )
            try:
                check_resp = await client.get(session_url)
            except (httpx.TimeoutException, httpx.ConnectError) as exc:
                raise TransientProviderError(
                    f"Falha ao verificar sessao: {exc}"
                ) from exc

            logger.info(
                "adk_session_check",
                url=session_url,
                status=check_resp.status_code,
            )

            session_state = self._extract_session_state(metadata)
            need_create = check_resp.status_code == 404

            # If session exists but has stale state (e.g. different article),
            # delete and recreate so the agent sees fresh context variables.
            if not need_create and check_resp.status_code < 400 and session_state:
                try:
                    await client.delete(session_url)
                except (httpx.TimeoutException, httpx.ConnectError):
                    pass  # best-effort delete; create will overwrite
                need_create = True

            if need_create:
                session_body = self._build_session_body(session_state)
                logger.info(
                    "adk_session_create",
                    url=session_url,
                    body=session_body,
                )
                try:
                    create_resp = await client.post(
                        session_url, json=session_body
                    )
                except (httpx.TimeoutException, httpx.ConnectError) as exc:
                    raise TransientProviderError(
                        f"Falha ao criar sessao: {exc}"
                    ) from exc

                logger.info(
                    "adk_session_create_result",
                    status=create_resp.status_code,
                    body=create_resp.text[:500],
                )
                if create_resp.status_code >= 400:
                    self._handle_error_status(create_resp)
            elif check_resp.status_code >= 500:
                self._handle_error_status(check_resp)

            run_body: dict[str, Any] = {
                "appName": app_name,
                "userId": user_id,
                "sessionId": effective_session_id,
                "newMessage": {
                    "role": "user",
                    "parts": parts,
                },
            }

            logger.info(
                "adk_run",
                url=f"{base}/run",
                body_keys=list(run_body.keys()),
                app_name=app_name,
                user_id=user_id,
                session_id=effective_session_id,
            )

            try:
                response = await client.post(
                    f"{base}/run", json=run_body, headers=headers
                )
            except httpx.TimeoutException as exc:
                raise TransientProviderError(
                    f"Timeout ao chamar runtime: {exc}"
                ) from exc
            except httpx.ConnectError as exc:
                raise TransientProviderError(
                    f"Conexao recusada pelo runtime: {exc}"
                ) from exc

        self._handle_error_status(response)
        return response.json()

    async def create_session(
        self,
        *,
        runtime_endpoint: str,
        user_id: str,
        initial_state: dict[str, Any] | None = None,
        timeout_seconds: float = 30.0,
    ) -> dict[str, Any]:
        base = self._base_url(runtime_endpoint)
        app_name = await self._discover_app_name(base)
        session_id = str(uuid.uuid4())

        body = self._build_session_body(initial_state)

        async with httpx.AsyncClient(timeout=timeout_seconds) as client:
            try:
                response = await client.post(
                    f"{base}/apps/{app_name}/users/{user_id}/sessions/{session_id}",
                    json=body,
                )
            except (httpx.TimeoutException, httpx.ConnectError) as exc:
                raise TransientProviderError(str(exc)) from exc

        self._handle_error_status(response)
        result = response.json()
        if isinstance(result, dict):
            result.setdefault("session_id", session_id)
        return result

    async def list_sessions(
        self,
        *,
        runtime_endpoint: str,
        user_id: str,
        timeout_seconds: float = 30.0,
    ) -> list[dict[str, Any]]:
        base = self._base_url(runtime_endpoint)
        app_name = await self._discover_app_name(base)

        async with httpx.AsyncClient(timeout=timeout_seconds) as client:
            try:
                response = await client.get(
                    f"{base}/apps/{app_name}/users/{user_id}/sessions"
                )
            except (httpx.TimeoutException, httpx.ConnectError) as exc:
                raise TransientProviderError(str(exc)) from exc

        if response.status_code == 404:
            return []

        self._handle_error_status(response)
        data = response.json()
        if isinstance(data, list):
            return data
        return data.get("sessions", [])

    async def get_session(
        self,
        *,
        runtime_endpoint: str,
        session_id: str,
        user_id: str,
        timeout_seconds: float = 30.0,
    ) -> dict[str, Any]:
        base = self._base_url(runtime_endpoint)
        app_name = await self._discover_app_name(base)

        async with httpx.AsyncClient(timeout=timeout_seconds) as client:
            try:
                response = await client.get(
                    f"{base}/apps/{app_name}/users/{user_id}/sessions/{session_id}"
                )
            except (httpx.TimeoutException, httpx.ConnectError) as exc:
                raise TransientProviderError(str(exc)) from exc

        self._handle_error_status(response)
        return response.json()

    async def delete_session(
        self,
        *,
        runtime_endpoint: str,
        session_id: str,
        user_id: str,
        timeout_seconds: float = 30.0,
    ) -> None:
        base = self._base_url(runtime_endpoint)
        app_name = await self._discover_app_name(base)

        async with httpx.AsyncClient(timeout=timeout_seconds) as client:
            try:
                response = await client.delete(
                    f"{base}/apps/{app_name}/users/{user_id}/sessions/{session_id}"
                )
            except (httpx.TimeoutException, httpx.ConnectError) as exc:
                raise TransientProviderError(str(exc)) from exc

        self._handle_error_status(response)

    @staticmethod
    def _handle_error_status(response: httpx.Response) -> None:
        if response.status_code < 400:
            return

        try:
            body = response.json()
            error = body.get("error", {}) if isinstance(body, dict) else {}
            detail = (
                error.get("detail", response.text[:200])
                if isinstance(error, dict)
                else response.text[:200]
            )
        except Exception:
            detail = response.text[:200]

        if response.status_code >= 500:
            raise TransientProviderError(
                f"Runtime retornou {response.status_code}: {detail}"
            )

        raise NonTransientProviderError(
            f"Runtime retornou {response.status_code}: {detail}",
            status_code=response.status_code,
        )
