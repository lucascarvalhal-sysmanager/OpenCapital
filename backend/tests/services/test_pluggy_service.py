from __future__ import annotations

from unittest.mock import MagicMock, patch

import httpx
import pytest

from app.core.config import Settings
from app.services.pluggy_service import PluggyError, PluggyService, PluggyTransientError


# ---------------------------------------------------------------------------
# Fake Firestore helpers
# ---------------------------------------------------------------------------


class _FakeDocRef:
    def __init__(self, store: dict, doc_id: str) -> None:
        self._store = store
        self._doc_id = doc_id

    def set(self, data: dict) -> None:
        self._store[self._doc_id] = dict(data)

    def update(self, data: dict) -> None:
        if self._doc_id not in self._store:
            raise Exception(f"Document {self._doc_id} not found")
        self._store[self._doc_id].update(data)

    def get(self) -> MagicMock:
        doc = MagicMock()
        if self._doc_id in self._store:
            doc.exists = True
            doc.to_dict.return_value = self._store[self._doc_id]
        else:
            doc.exists = False
            doc.to_dict.return_value = None
        return doc


class _FakeCollection:
    def __init__(self, store: dict) -> None:
        self._store = store

    def document(self, doc_id: str) -> _FakeDocRef:
        return _FakeDocRef(self._store, doc_id)

    def where(self, field: str, op: str, value: str) -> _FakeCollection:
        # Simple filter for != "disconnected"
        filtered = {
            k: v for k, v in self._store.items() if v.get(field) != value
        }
        return _FakeCollection(filtered)

    def stream(self) -> list:
        docs = []
        for doc_id, data in self._store.items():
            doc = MagicMock()
            doc.id = doc_id
            doc.to_dict.return_value = data
            docs.append(doc)
        return docs


class _FakeDB:
    def __init__(self) -> None:
        self._collections: dict[str, dict] = {}

    def collection(self, name: str) -> _FakeCollection:
        if name not in self._collections:
            self._collections[name] = {}
        col = _FakeCollection(self._collections[name])
        # Support nested .document().collection() pattern
        original_document = col.document

        def patched_document(doc_id: str) -> _FakeDocRef:
            ref = original_document(doc_id)
            original_set = ref.set
            original_update = ref.update

            def collection_from_ref(sub_name: str) -> _FakeCollection:
                key = f"{name}/{doc_id}/{sub_name}"
                if key not in self._collections:
                    self._collections[key] = {}
                return _FakeCollection(self._collections[key])

            ref.collection = collection_from_ref
            ref.set = original_set
            ref.update = original_update
            return ref

        col.document = patched_document
        return col


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


def _settings(**overrides: str) -> Settings:
    defaults = {
        "pluggy_client_id": "test-client-id",
        "pluggy_client_secret": "test-client-secret",
        "pluggy_api_base_url": "https://api.pluggy.ai",
    }
    defaults.update(overrides)
    return Settings(**defaults)


def _mock_response(status_code: int = 200, json_data: dict | None = None) -> httpx.Response:
    resp = MagicMock(spec=httpx.Response)
    resp.status_code = status_code
    resp.json.return_value = json_data or {}
    resp.text = ""
    return resp


def _make_service(db: _FakeDB | None = None) -> PluggyService:
    return PluggyService(settings=_settings(), db=db or _FakeDB())


def _patch_httpx():
    return patch("app.services.pluggy_service.httpx.Client")


# ---------------------------------------------------------------------------
# Authentication tests
# ---------------------------------------------------------------------------


class TestAuthentication:
    def test_authenticate_obtains_api_key(self) -> None:
        svc = _make_service()
        auth_resp = _mock_response(200, {"apiKey": "jwt-token-abc12345"})

        with _patch_httpx() as MockClient:
            client = MagicMock()
            MockClient.return_value.__enter__ = MagicMock(return_value=client)
            MockClient.return_value.__exit__ = MagicMock(return_value=False)
            client.post.return_value = auth_resp

            key = svc._authenticate()
            assert key == "jwt-token-abc12345"
            client.post.assert_called_once()

    def test_authenticate_caches_key(self) -> None:
        svc = _make_service()
        auth_resp = _mock_response(200, {"apiKey": "cached-key-12345678"})

        with _patch_httpx() as MockClient:
            client = MagicMock()
            MockClient.return_value.__enter__ = MagicMock(return_value=client)
            MockClient.return_value.__exit__ = MagicMock(return_value=False)
            client.post.return_value = auth_resp

            key1 = svc._authenticate()
            key2 = svc._authenticate()
            assert key1 == key2
            # Only one call — second one used cache
            assert client.post.call_count == 1

    def test_authenticate_raises_on_4xx(self) -> None:
        svc = _make_service()
        auth_resp = _mock_response(401, {})

        with _patch_httpx() as MockClient:
            client = MagicMock()
            MockClient.return_value.__enter__ = MagicMock(return_value=client)
            MockClient.return_value.__exit__ = MagicMock(return_value=False)
            client.post.return_value = auth_resp

            with pytest.raises(PluggyError, match="Auth 401"):
                svc._authenticate()

    def test_authenticate_raises_transient_on_5xx(self) -> None:
        svc = _make_service()
        auth_resp = _mock_response(500, {})

        with _patch_httpx() as MockClient:
            client = MagicMock()
            MockClient.return_value.__enter__ = MagicMock(return_value=client)
            MockClient.return_value.__exit__ = MagicMock(return_value=False)
            client.post.return_value = auth_resp

            with pytest.raises(PluggyTransientError, match="Auth 500"):
                svc._authenticate()

    def test_authenticate_raises_transient_on_timeout(self) -> None:
        svc = _make_service()

        with _patch_httpx() as MockClient:
            client = MagicMock()
            MockClient.return_value.__enter__ = MagicMock(return_value=client)
            MockClient.return_value.__exit__ = MagicMock(return_value=False)
            client.post.side_effect = httpx.TimeoutException("timeout")

            with pytest.raises(PluggyTransientError, match="timeout"):
                svc._authenticate()


# ---------------------------------------------------------------------------
# _request tests
# ---------------------------------------------------------------------------


class TestRequest:
    def _setup_authenticated_service(self) -> tuple[PluggyService, MagicMock]:
        svc = _make_service()
        # Pre-set API key to skip auth call
        svc._api_key = "pre-set-key-12345678"
        svc._api_key_expires_at = float("inf")
        return svc, MagicMock()

    def test_request_success(self) -> None:
        svc, client = self._setup_authenticated_service()
        resp = _mock_response(200, {"result": "ok"})
        client.request.return_value = resp

        with _patch_httpx() as MockClient:
            MockClient.return_value.__enter__ = MagicMock(return_value=client)
            MockClient.return_value.__exit__ = MagicMock(return_value=False)
            result = svc._request("GET", "/test")

        assert result == {"result": "ok"}

    def test_request_401_refreshes_auth(self) -> None:
        svc = _make_service()
        svc._api_key = "expired-key-12345678"
        svc._api_key_expires_at = float("inf")

        auth_resp = _mock_response(200, {"apiKey": "new-key-12345678xx"})
        resp_401 = _mock_response(401, {})
        resp_ok = _mock_response(200, {"result": "refreshed"})

        call_count = 0

        with _patch_httpx() as MockClient:
            client = MagicMock()
            MockClient.return_value.__enter__ = MagicMock(return_value=client)
            MockClient.return_value.__exit__ = MagicMock(return_value=False)

            def side_effect_request(method, path, **kwargs):
                nonlocal call_count
                call_count += 1
                if call_count == 1:
                    return resp_401
                return resp_ok

            client.request.side_effect = side_effect_request
            client.post.return_value = auth_resp

            result = svc._request("GET", "/test")
            assert result == {"result": "refreshed"}

    def test_request_5xx_raises_transient(self) -> None:
        svc, client = self._setup_authenticated_service()
        resp = _mock_response(502, {})
        client.request.return_value = resp

        with _patch_httpx() as MockClient:
            MockClient.return_value.__enter__ = MagicMock(return_value=client)
            MockClient.return_value.__exit__ = MagicMock(return_value=False)
            with pytest.raises(PluggyTransientError, match="502"):
                svc._request("GET", "/test")

    def test_request_4xx_raises_permanent(self) -> None:
        svc, client = self._setup_authenticated_service()
        resp = _mock_response(422, {})
        client.request.return_value = resp

        with _patch_httpx() as MockClient:
            MockClient.return_value.__enter__ = MagicMock(return_value=client)
            MockClient.return_value.__exit__ = MagicMock(return_value=False)
            with pytest.raises(PluggyError, match="422"):
                svc._request("GET", "/test")

    def test_request_204_returns_empty_dict(self) -> None:
        svc, client = self._setup_authenticated_service()
        resp = _mock_response(204, {})
        client.request.return_value = resp

        with _patch_httpx() as MockClient:
            MockClient.return_value.__enter__ = MagicMock(return_value=client)
            MockClient.return_value.__exit__ = MagicMock(return_value=False)
            result = svc._request("DELETE", "/items/123")
            assert result == {}


# ---------------------------------------------------------------------------
# Connect Token tests
# ---------------------------------------------------------------------------


class TestConnectToken:
    def test_create_connect_token(self) -> None:
        svc = _make_service()
        svc._api_key = "valid-key-12345678"
        svc._api_key_expires_at = float("inf")

        resp = _mock_response(200, {"accessToken": "connect-jwt-token"})

        with _patch_httpx() as MockClient:
            client = MagicMock()
            MockClient.return_value.__enter__ = MagicMock(return_value=client)
            MockClient.return_value.__exit__ = MagicMock(return_value=False)
            client.request.return_value = resp

            token = svc.create_connect_token("user-123")
            assert token == "connect-jwt-token"
            client.request.assert_called_once()
            call_args = client.request.call_args
            assert call_args[0] == ("POST", "/connect_token")


# ---------------------------------------------------------------------------
# Item Management tests
# ---------------------------------------------------------------------------


class TestItemManagement:
    def _make_svc_with_db(self) -> tuple[PluggyService, _FakeDB]:
        db = _FakeDB()
        svc = PluggyService(settings=_settings(), db=db)
        svc._api_key = "valid-key-12345678"
        svc._api_key_expires_at = float("inf")
        return svc, db

    def test_register_item(self) -> None:
        svc, db = self._make_svc_with_db()

        api_resp = _mock_response(200, {
            "id": "item-abc",
            "status": "UPDATED",
            "connector": {
                "id": 201,
                "name": "Banco do Brasil",
                "institutionUrl": "https://logo.bb.com",
                "imageUrl": "https://img.bb.com",
            },
            "lastUpdatedAt": "2026-03-15T10:00:00Z",
        })

        with _patch_httpx() as MockClient:
            client = MagicMock()
            MockClient.return_value.__enter__ = MagicMock(return_value=client)
            MockClient.return_value.__exit__ = MagicMock(return_value=False)
            client.request.return_value = api_resp

            result = svc.register_item("user-123", "item-abc")

        assert result["item_id"] == "item-abc"
        assert result["institution_name"] == "Banco do Brasil"
        assert result["connector_id"] == 201
        assert result["status"] == "connected"
        assert result["pluggy_status"] == "UPDATED"
        assert result["institution_logo"] == "https://logo.bb.com"

        # Verify saved in Firestore
        stored = db._collections.get("users/user-123/pluggy_items", {})
        assert "item-abc" in stored

    def test_list_items_excludes_disconnected(self) -> None:
        svc, db = self._make_svc_with_db()

        # Seed data
        key = "users/user-123/pluggy_items"
        db._collections[key] = {
            "item-1": {"item_id": "item-1", "status": "connected", "institution_name": "BB"},
            "item-2": {"item_id": "item-2", "status": "disconnected", "institution_name": "Itau"},
            "item-3": {"item_id": "item-3", "status": "connected", "institution_name": "Nubank"},
        }

        items = svc.list_items("user-123")
        assert len(items) == 2
        names = {i["institution_name"] for i in items}
        assert names == {"BB", "Nubank"}

    def test_disconnect_item(self) -> None:
        svc, db = self._make_svc_with_db()

        key = "users/user-123/pluggy_items"
        db._collections[key] = {
            "item-abc": {
                "item_id": "item-abc",
                "status": "connected",
                "institution_name": "BB",
            },
        }

        delete_resp = _mock_response(200, {})

        with _patch_httpx() as MockClient:
            client = MagicMock()
            MockClient.return_value.__enter__ = MagicMock(return_value=client)
            MockClient.return_value.__exit__ = MagicMock(return_value=False)
            client.request.return_value = delete_resp

            svc.disconnect_item("user-123", "item-abc")

        stored = db._collections[key]["item-abc"]
        assert stored["status"] == "disconnected"
        assert stored["disconnected_at"] is not None

    def test_disconnect_item_continues_on_api_4xx(self) -> None:
        """If Pluggy API returns 404 (item already gone), we still soft-delete locally."""
        svc, db = self._make_svc_with_db()

        key = "users/user-123/pluggy_items"
        db._collections[key] = {
            "item-gone": {"item_id": "item-gone", "status": "connected", "institution_name": "X"},
        }

        # First call for DELETE /items/item-gone → 404
        delete_resp = _mock_response(404, {})
        # Auth call (in case _request re-auths)
        auth_resp = _mock_response(200, {"apiKey": "key-for-delete1"})

        with _patch_httpx() as MockClient:
            client = MagicMock()
            MockClient.return_value.__enter__ = MagicMock(return_value=client)
            MockClient.return_value.__exit__ = MagicMock(return_value=False)
            client.request.return_value = delete_resp
            client.post.return_value = auth_resp

            svc.disconnect_item("user-123", "item-gone")

        stored = db._collections[key]["item-gone"]
        assert stored["status"] == "disconnected"


# ---------------------------------------------------------------------------
# Router tests
# ---------------------------------------------------------------------------


class TestPluggyRouter:
    def test_connect_token_endpoint(self) -> None:
        from unittest.mock import patch as mock_patch

        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app, raise_server_exceptions=False)

        with (
            mock_patch("app.api.v1.pluggy_router._get_pluggy_service") as mock_svc_fn,
            mock_patch("app.api.deps.verify_access_token") as mock_verify,
        ):
            mock_verify.return_value = MagicMock(uid="user-1", email="u@x.com", role="trader", subscription="active", must_change_password=False, claims={})
            mock_svc = MagicMock()
            mock_svc.create_connect_token.return_value = "test-access-token"
            mock_svc_fn.return_value = mock_svc

            resp = client.post(
                "/api/v1/pluggy/connect-token",
                headers={"Authorization": "Bearer fake-token", "Origin": "http://localhost:3000"},
            )

        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["accessToken"] == "test-access-token"

    def test_list_items_endpoint(self) -> None:
        from unittest.mock import patch as mock_patch

        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app, raise_server_exceptions=False)

        with (
            mock_patch("app.api.v1.pluggy_router._get_pluggy_service") as mock_svc_fn,
            mock_patch("app.api.deps.verify_access_token") as mock_verify,
        ):
            mock_verify.return_value = MagicMock(uid="user-1", email="u@x.com", role="trader", subscription="active", must_change_password=False, claims={})
            mock_svc = MagicMock()
            mock_svc.list_items.return_value = [
                {
                    "item_id": "i1",
                    "institution_name": "BB",
                    "institution_logo": None,
                    "connector_id": 1,
                    "status": "connected",
                    "pluggy_status": "UPDATED",
                    "connected_at": "2026-03-15T00:00:00Z",
                    "last_sync_at": None,
                    "disconnected_at": None,
                    "error_message": None,
                },
            ]
            mock_svc_fn.return_value = mock_svc

            resp = client.get(
                "/api/v1/pluggy/items",
                headers={"Authorization": "Bearer fake-token"},
            )

        assert resp.status_code == 200
        items = resp.json()["data"]["items"]
        assert len(items) == 1
        assert items[0]["item_id"] == "i1"

    def test_register_item_endpoint(self) -> None:
        from unittest.mock import patch as mock_patch

        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app, raise_server_exceptions=False)

        with (
            mock_patch("app.api.v1.pluggy_router._get_pluggy_service") as mock_svc_fn,
            mock_patch("app.api.v1.pluggy_router._get_audit_service") as mock_audit_fn,
            mock_patch("app.api.deps.verify_access_token") as mock_verify,
        ):
            mock_verify.return_value = MagicMock(uid="user-1", email="u@x.com", role="trader", subscription="active", must_change_password=False, claims={})
            mock_svc = MagicMock()
            mock_svc.register_item.return_value = {
                "item_id": "item-new",
                "institution_name": "Nubank",
                "institution_logo": None,
                "connector_id": 5,
                "status": "connected",
                "pluggy_status": "UPDATED",
                "connected_at": "2026-03-15T00:00:00Z",
                "last_sync_at": None,
                "disconnected_at": None,
                "error_message": None,
            }
            mock_svc_fn.return_value = mock_svc
            mock_audit_fn.return_value = MagicMock()

            resp = client.post(
                "/api/v1/pluggy/items",
                headers={"Authorization": "Bearer fake-token", "Origin": "http://localhost:3000"},
                json={"itemId": "item-new"},
            )

        assert resp.status_code == 201
        assert resp.json()["data"]["item"]["item_id"] == "item-new"

    def test_disconnect_item_endpoint(self) -> None:
        from unittest.mock import patch as mock_patch

        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app, raise_server_exceptions=False)

        with (
            mock_patch("app.api.v1.pluggy_router._get_pluggy_service") as mock_svc_fn,
            mock_patch("app.api.v1.pluggy_router._get_audit_service") as mock_audit_fn,
            mock_patch("app.api.deps.verify_access_token") as mock_verify,
        ):
            mock_verify.return_value = MagicMock(uid="user-1", email="u@x.com", role="trader", subscription="active", must_change_password=False, claims={})
            mock_svc = MagicMock()
            mock_svc_fn.return_value = mock_svc
            mock_audit_fn.return_value = MagicMock()

            resp = client.delete(
                "/api/v1/pluggy/items/item-old",
                headers={"Authorization": "Bearer fake-token", "Origin": "http://localhost:3000"},
            )

        assert resp.status_code == 200
        assert "desconectada" in resp.json()["data"]["message"]
