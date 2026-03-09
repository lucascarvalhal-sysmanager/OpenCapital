from __future__ import annotations

import pytest

from app.services.agent_provider import CloudRunAgentProvider, NonTransientProviderError, TransientProviderError

_OK = 200
_NO_CONTENT = 204
_NOT_FOUND = 404


class _FakeResponse:
    def __init__(self, status_code: int, body: dict | list | str = "") -> None:
        self.status_code = status_code
        self._body = body
        self.text = body if isinstance(body, str) else ""

    def json(self):
        if isinstance(self._body, (dict, list)):
            return self._body
        return {}


class _FakeAsyncClient:
    """Captures HTTP calls and returns pre-configured responses."""

    def __init__(
        self,
        responses: list[_FakeResponse] | None = None,
        *,
        raise_exc: Exception | None = None,
    ) -> None:
        self._responses = list(responses) if responses else []
        self._raise_exc = raise_exc
        self.calls: list[dict] = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        pass

    async def _dispatch(self, method: str, url: str, **kwargs) -> _FakeResponse:
        self.calls.append({"method": method, "url": url, **kwargs})
        if self._raise_exc:
            raise self._raise_exc
        assert self._responses, f"No responses left for {method} {url}"
        return self._responses.pop(0)

    async def post(self, url, **kwargs):
        return await self._dispatch("POST", url, **kwargs)

    async def get(self, url, **kwargs):
        return await self._dispatch("GET", url, **kwargs)

    async def delete(self, url, **kwargs):
        return await self._dispatch("DELETE", url, **kwargs)


def _list_apps(apps: list[str] | None = None) -> _FakeResponse:
    return _FakeResponse(_OK, apps or ["my-agent"])


def _session_missing() -> _FakeResponse:
    """GET session → 404 (does not exist)."""
    return _FakeResponse(_NOT_FOUND, "Not found")


def _session_found() -> _FakeResponse:
    """GET session → 200 (already exists with state)."""
    return _FakeResponse(_OK, {"id": "existing"})


def _session_created() -> _FakeResponse:
    """POST session → 200 (created)."""
    return _FakeResponse(_OK, {})


# ---------------------------------------------------------------------------
# invoke — flow: list-apps → GET session → (POST session if 404) → POST /run
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_invoke_creates_session_when_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    """First call: session doesn't exist → GET 404 → POST create → POST /run."""
    provider = CloudRunAgentProvider()
    events = [{"author": "model", "content": {"parts": [{"text": "pong"}]}}]
    fake_client = _FakeAsyncClient(responses=[
        _list_apps(),          # GET /list-apps
        _session_missing(),    # GET session → 404
        _session_created(),    # POST session → 200
        _FakeResponse(_OK, events),  # POST /run
    ])
    monkeypatch.setattr("app.services.agent_provider.httpx.AsyncClient", lambda **_: fake_client)

    result = await provider.invoke(
        runtime_endpoint="https://agent.run.app",
        user_input="ping",
        request_id="req-1",
    )

    assert result == events
    assert fake_client.calls[0]["method"] == "GET"   # list-apps
    assert fake_client.calls[1]["method"] == "GET"   # check session
    assert fake_client.calls[2]["method"] == "POST"  # create session
    assert fake_client.calls[3]["method"] == "POST"  # /run
    assert fake_client.calls[3]["url"] == "https://agent.run.app/run"
    body = fake_client.calls[3]["json"]
    assert body["appName"] == "my-agent"
    assert body["newMessage"]["parts"][0]["text"] == "ping"


@pytest.mark.asyncio
async def test_invoke_skips_create_when_session_exists(monkeypatch: pytest.MonkeyPatch) -> None:
    """Second call: session already exists → GET 200 → skip POST → POST /run."""
    provider = CloudRunAgentProvider()
    fake_client = _FakeAsyncClient(responses=[
        _list_apps(),        # GET /list-apps
        _session_found(),    # GET session → 200 (exists)
        _FakeResponse(_OK, []),  # POST /run
    ])
    monkeypatch.setattr("app.services.agent_provider.httpx.AsyncClient", lambda **_: fake_client)

    await provider.invoke(
        runtime_endpoint="https://agent.run.app",
        user_input="hello",
    )

    # Only 3 calls: list-apps + GET session + /run (no POST session)
    assert len(fake_client.calls) == 3
    assert fake_client.calls[1]["method"] == "GET"   # check session
    assert fake_client.calls[2]["method"] == "POST"  # /run directly


@pytest.mark.asyncio
async def test_invoke_passes_state_on_session_create(monkeypatch: pytest.MonkeyPatch) -> None:
    provider = CloudRunAgentProvider()
    fake_client = _FakeAsyncClient(responses=[
        _list_apps(),
        _session_missing(),
        _session_created(),
        _FakeResponse(_OK, []),
    ])
    monkeypatch.setattr("app.services.agent_provider.httpx.AsyncClient", lambda **_: fake_client)

    await provider.invoke(
        runtime_endpoint="https://agent.run.app",
        user_input="ola",
        metadata={
            "user_id": "user-1",
            "userName": "Joao",
            "investmentProfile": "moderado",
            "investmentMode": "swing",
            "experienceYears": 3,
            "riskToleranceLevel": "medio",
            "marketKnowledge": "intermediario",
            "agentId": "abc",  # should NOT be in state
        },
    )

    # POST session is calls[2] (after list-apps + GET session)
    session_body = fake_client.calls[2]["json"]
    # Flat body with profile fields only
    assert session_body["userName"] == "Joao"
    assert session_body["investmentProfile"] == "moderado"
    assert session_body["investmentMode"] == "swing"
    assert session_body["experienceYears"] == 3
    assert session_body["riskToleranceLevel"] == "medio"
    assert session_body["marketKnowledge"] == "intermediario"
    assert "agentId" not in session_body
    assert "user_id" not in session_body


@pytest.mark.asyncio
async def test_invoke_with_image(monkeypatch: pytest.MonkeyPatch) -> None:
    provider = CloudRunAgentProvider()
    fake_client = _FakeAsyncClient(responses=[
        _list_apps(),
        _session_missing(),
        _session_created(),
        _FakeResponse(_OK, []),
    ])
    monkeypatch.setattr("app.services.agent_provider.httpx.AsyncClient", lambda **_: fake_client)

    await provider.invoke(
        runtime_endpoint="https://agent.run.app",
        user_input="analyze this",
        metadata={"image_base64": "abc123", "image_mime_type": "image/jpeg"},
    )

    run_body = fake_client.calls[3]["json"]
    parts = run_body["newMessage"]["parts"]
    assert len(parts) == 2
    assert parts[0]["text"] == "analyze this"
    assert parts[1]["inlineData"]["data"] == "abc123"
    assert parts[1]["inlineData"]["mimeType"] == "image/jpeg"


@pytest.mark.asyncio
async def test_invoke_caches_app_name(monkeypatch: pytest.MonkeyPatch) -> None:
    provider = CloudRunAgentProvider()
    fake_client = _FakeAsyncClient(responses=[
        _list_apps(["cached-app"]),
        _session_missing(),
        _session_created(),
        _FakeResponse(_OK, []),
        # Second invoke — session exists now, no list-apps needed
        _session_found(),
        _FakeResponse(_OK, []),
    ])
    monkeypatch.setattr("app.services.agent_provider.httpx.AsyncClient", lambda **_: fake_client)

    await provider.invoke(runtime_endpoint="https://agent.run.app", user_input="first")
    await provider.invoke(runtime_endpoint="https://agent.run.app", user_input="second")

    urls = [c["url"] for c in fake_client.calls]
    assert urls.count("https://agent.run.app/list-apps") == 1


@pytest.mark.asyncio
async def test_invoke_timeout_raises_transient(monkeypatch: pytest.MonkeyPatch) -> None:
    import httpx

    provider = CloudRunAgentProvider()
    get_count = 0

    class _Client:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def get(self, url, **kwargs):
            nonlocal get_count
            get_count += 1
            if get_count == 1:
                return _list_apps()  # list-apps
            return _session_found()  # session exists

        async def post(self, url, **kwargs):
            raise httpx.TimeoutException("timeout")

    monkeypatch.setattr("app.services.agent_provider.httpx.AsyncClient", lambda **_: _Client())

    with pytest.raises(TransientProviderError, match="Timeout"):
        await provider.invoke(runtime_endpoint="https://agent.run.app", user_input="ping")


@pytest.mark.asyncio
async def test_invoke_5xx_raises_transient(monkeypatch: pytest.MonkeyPatch) -> None:
    provider = CloudRunAgentProvider()
    fake_client = _FakeAsyncClient(responses=[
        _list_apps(),
        _session_found(),
        _FakeResponse(503, "Service Unavailable"),
    ])
    monkeypatch.setattr("app.services.agent_provider.httpx.AsyncClient", lambda **_: fake_client)

    with pytest.raises(TransientProviderError, match="503"):
        await provider.invoke(runtime_endpoint="https://agent.run.app", user_input="ping")


@pytest.mark.asyncio
async def test_invoke_4xx_raises_non_transient(monkeypatch: pytest.MonkeyPatch) -> None:
    provider = CloudRunAgentProvider()
    fake_client = _FakeAsyncClient(responses=[
        _list_apps(),
        _session_found(),
        _FakeResponse(422, "Validation error"),
    ])
    monkeypatch.setattr("app.services.agent_provider.httpx.AsyncClient", lambda **_: fake_client)

    with pytest.raises(NonTransientProviderError, match="422"):
        await provider.invoke(runtime_endpoint="https://agent.run.app", user_input="ping")


@pytest.mark.asyncio
async def test_invoke_connect_error_raises_transient(monkeypatch: pytest.MonkeyPatch) -> None:
    import httpx

    provider = CloudRunAgentProvider()
    get_count = 0

    class _Client:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def get(self, url, **kwargs):
            nonlocal get_count
            get_count += 1
            if get_count == 1:
                return _list_apps()
            return _session_found()

        async def post(self, url, **kwargs):
            raise httpx.ConnectError("refused")

    monkeypatch.setattr("app.services.agent_provider.httpx.AsyncClient", lambda **_: _Client())

    with pytest.raises(TransientProviderError, match="Conexao recusada"):
        await provider.invoke(runtime_endpoint="https://agent.run.app", user_input="ping")


@pytest.mark.asyncio
async def test_invoke_session_check_5xx_raises_transient(monkeypatch: pytest.MonkeyPatch) -> None:
    """If GET session returns 5xx, invoke should raise TransientProviderError."""
    provider = CloudRunAgentProvider()
    fake_client = _FakeAsyncClient(responses=[
        _list_apps(),
        _FakeResponse(500, "Internal Server Error"),
    ])
    monkeypatch.setattr("app.services.agent_provider.httpx.AsyncClient", lambda **_: fake_client)

    with pytest.raises(TransientProviderError, match="500"):
        await provider.invoke(runtime_endpoint="https://agent.run.app", user_input="ping")


# ---------------------------------------------------------------------------
# create_session
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_create_session_success(monkeypatch: pytest.MonkeyPatch) -> None:
    provider = CloudRunAgentProvider()
    fake_client = _FakeAsyncClient(responses=[
        _list_apps(["my-agent"]),
        _FakeResponse(_OK, {"id": "sess-adk"}),
    ])
    monkeypatch.setattr("app.services.agent_provider.httpx.AsyncClient", lambda **_: fake_client)

    result = await provider.create_session(
        runtime_endpoint="https://agent.run.app",
        user_id="user-1",
    )

    assert "session_id" in result
    # Verify the POST body is a flat dict with initial_state fields
    body = fake_client.calls[1]["json"]
    assert isinstance(body, dict)


# ---------------------------------------------------------------------------
# list_sessions
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_list_sessions_returns_list(monkeypatch: pytest.MonkeyPatch) -> None:
    provider = CloudRunAgentProvider()
    fake_client = _FakeAsyncClient(responses=[
        _list_apps(),
        _FakeResponse(_OK, [{"id": "s1"}]),
    ])
    monkeypatch.setattr("app.services.agent_provider.httpx.AsyncClient", lambda **_: fake_client)

    sessions = await provider.list_sessions(
        runtime_endpoint="https://agent.run.app",
        user_id="user-1",
    )

    assert len(sessions) == 1
    assert fake_client.calls[1]["url"] == "https://agent.run.app/apps/my-agent/users/user-1/sessions"


@pytest.mark.asyncio
async def test_list_sessions_404_returns_empty(monkeypatch: pytest.MonkeyPatch) -> None:
    provider = CloudRunAgentProvider()
    fake_client = _FakeAsyncClient(responses=[
        _list_apps(),
        _FakeResponse(_NOT_FOUND, "Not found"),
    ])
    monkeypatch.setattr("app.services.agent_provider.httpx.AsyncClient", lambda **_: fake_client)

    sessions = await provider.list_sessions(
        runtime_endpoint="https://agent.run.app",
        user_id="user-1",
    )

    assert sessions == []


# ---------------------------------------------------------------------------
# get_session / delete_session
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_get_session_success(monkeypatch: pytest.MonkeyPatch) -> None:
    provider = CloudRunAgentProvider()
    session_data = {"id": "s1", "events": [{"author": "user", "content": {"parts": [{"text": "hello"}]}}]}
    fake_client = _FakeAsyncClient(responses=[
        _list_apps(),
        _FakeResponse(_OK, session_data),
    ])
    monkeypatch.setattr("app.services.agent_provider.httpx.AsyncClient", lambda **_: fake_client)

    result = await provider.get_session(
        runtime_endpoint="https://agent.run.app",
        session_id="s1",
        user_id="user-1",
    )

    assert result["events"][0]["content"]["parts"][0]["text"] == "hello"


@pytest.mark.asyncio
async def test_delete_session_success(monkeypatch: pytest.MonkeyPatch) -> None:
    provider = CloudRunAgentProvider()
    fake_client = _FakeAsyncClient(responses=[
        _list_apps(),
        _FakeResponse(_NO_CONTENT, {}),
    ])
    monkeypatch.setattr("app.services.agent_provider.httpx.AsyncClient", lambda **_: fake_client)

    await provider.delete_session(
        runtime_endpoint="https://agent.run.app",
        session_id="s1",
        user_id="user-1",
    )

    assert fake_client.calls[1]["method"] == "DELETE"


# ---------------------------------------------------------------------------
# _discover_app_name / edge cases
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_discover_no_apps_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    provider = CloudRunAgentProvider()
    fake_client = _FakeAsyncClient(responses=[_FakeResponse(_OK, [])])
    monkeypatch.setattr("app.services.agent_provider.httpx.AsyncClient", lambda **_: fake_client)

    with pytest.raises(NonTransientProviderError, match="Nenhum app"):
        await provider._discover_app_name("https://agent.run.app")


def test_empty_endpoint_raises_non_transient() -> None:
    provider = CloudRunAgentProvider()
    with pytest.raises(NonTransientProviderError, match="vazio"):
        provider._base_url("")
