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

    def set(self, data: dict, merge: bool = False) -> None:
        if merge and self._doc_id in self._store:
            self._store[self._doc_id].update(data)
        else:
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
        if op == "==":
            filtered = {
                k: v for k, v in self._store.items() if v.get(field) == value
            }
        else:  # != filter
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

    def test_disconnect_item_continues_on_api_4xx(self) -> None:  # noqa: E501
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
            mock_verify.return_value = MagicMock(
                uid="user-1", email="u@x.com", role="trader",
                subscription="active", must_change_password=False, claims={},
            )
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
            mock_verify.return_value = MagicMock(
                uid="user-1", email="u@x.com", role="trader",
                subscription="active", must_change_password=False, claims={},
            )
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
            mock_verify.return_value = MagicMock(
                uid="user-1", email="u@x.com", role="trader",
                subscription="active", must_change_password=False, claims={},
            )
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
            mock_verify.return_value = MagicMock(
                uid="user-1", email="u@x.com", role="trader",
                subscription="active", must_change_password=False, claims={},
            )
            mock_svc = MagicMock()
            mock_svc_fn.return_value = mock_svc
            mock_audit_fn.return_value = MagicMock()

            resp = client.delete(
                "/api/v1/pluggy/items/item-old",
                headers={"Authorization": "Bearer fake-token", "Origin": "http://localhost:3000"},
            )

        assert resp.status_code == 200
        assert "desconectada" in resp.json()["data"]["message"]


# ---------------------------------------------------------------------------
# Pagination tests
# ---------------------------------------------------------------------------


class TestFetchPaginated:
    def _make_svc(self) -> PluggyService:
        svc = _make_service()
        svc._api_key = "valid-key-12345678"
        svc._api_key_expires_at = float("inf")
        return svc

    def test_single_page(self) -> None:
        svc = self._make_svc()
        resp = _mock_response(200, {
            "results": [{"id": "inv-1"}],
            "totalPages": 1,
        })

        with _patch_httpx() as MockClient:
            client = MagicMock()
            MockClient.return_value.__enter__ = MagicMock(return_value=client)
            MockClient.return_value.__exit__ = MagicMock(return_value=False)
            client.request.return_value = resp

            result = svc.fetch_investments("item-abc")

        assert len(result) == 1
        assert result[0]["id"] == "inv-1"

    def test_multiple_pages(self) -> None:
        svc = self._make_svc()
        page1 = _mock_response(200, {
            "results": [{"id": "inv-1"}],
            "totalPages": 2,
        })
        page2 = _mock_response(200, {
            "results": [{"id": "inv-2"}],
            "totalPages": 2,
        })

        with _patch_httpx() as MockClient:
            client = MagicMock()
            MockClient.return_value.__enter__ = MagicMock(return_value=client)
            MockClient.return_value.__exit__ = MagicMock(return_value=False)
            client.request.side_effect = [page1, page2]

            result = svc.fetch_investments("item-abc")

        assert len(result) == 2
        assert result[0]["id"] == "inv-1"
        assert result[1]["id"] == "inv-2"


# ---------------------------------------------------------------------------
# Sync Item Investments tests
# ---------------------------------------------------------------------------


class TestSyncItemInvestments:
    def _make_svc_with_db(self) -> tuple[PluggyService, _FakeDB]:
        db = _FakeDB()
        svc = PluggyService(settings=_settings(), db=db)
        svc._api_key = "valid-key-12345678"
        svc._api_key_expires_at = float("inf")
        return svc, db

    def test_sync_item_success(self) -> None:
        svc, db = self._make_svc_with_db()

        # Seed pluggy_items
        db._collections["users/user-1/pluggy_items"] = {
            "item-1": {"item_id": "item-1", "status": "connected"},
        }

        # Mock API calls: GET /items/item-1, GET /investments, GET /investments/inv-1/transactions
        item_resp = _mock_response(200, {"id": "item-1", "status": "UPDATED"})
        inv_resp = _mock_response(200, {
            "results": [{"id": "inv-1", "name": "CDB BB", "type": "FIXED_INCOME", "amount": 1000}],
            "totalPages": 1,
        })
        txn_resp = _mock_response(200, {
            "results": [{"id": "txn-1", "type": "BUY", "amount": 1000, "date": "2026-03-10"}],
            "totalPages": 1,
        })

        call_count = 0

        with _patch_httpx() as MockClient:
            client = MagicMock()
            MockClient.return_value.__enter__ = MagicMock(return_value=client)
            MockClient.return_value.__exit__ = MagicMock(return_value=False)

            def side_effect(method, path, **kwargs):
                nonlocal call_count
                call_count += 1
                if call_count == 1:
                    return item_resp
                if call_count == 2:
                    return inv_resp
                return txn_resp

            client.request.side_effect = side_effect

            result = svc.sync_item_investments("user-1", "item-1")

        assert result["status"] == "success"
        assert result["investments_count"] == 1
        assert result["transactions_count"] == 1

        # Verify investment saved
        inv_stored = db._collections.get("users/user-1/investments", {})
        assert "inv-1" in inv_stored
        assert inv_stored["inv-1"]["name"] == "CDB BB"

        # Verify transaction saved
        txn_stored = db._collections.get("users/user-1/investment_transactions", {})
        assert "txn-1" in txn_stored

    def test_sync_item_bad_status_skips(self) -> None:
        svc, db = self._make_svc_with_db()

        db._collections["users/user-1/pluggy_items"] = {
            "item-1": {"item_id": "item-1", "status": "connected"},
        }

        item_resp = _mock_response(200, {"id": "item-1", "status": "LOGIN_ERROR"})

        with _patch_httpx() as MockClient:
            client = MagicMock()
            MockClient.return_value.__enter__ = MagicMock(return_value=client)
            MockClient.return_value.__exit__ = MagicMock(return_value=False)
            client.request.return_value = item_resp

            result = svc.sync_item_investments("user-1", "item-1")

        assert result["status"] == "error"
        assert result["investments_count"] == 0

        # Verify item marked with error
        stored = db._collections["users/user-1/pluggy_items"]["item-1"]
        assert stored["status"] == "error"
        assert "LOGIN_ERROR" in stored["error_message"]

    def test_sync_item_api_error_marks_item(self) -> None:
        svc, db = self._make_svc_with_db()

        db._collections["users/user-1/pluggy_items"] = {
            "item-1": {"item_id": "item-1", "status": "connected"},
        }

        error_resp = _mock_response(500, {})

        with _patch_httpx() as MockClient:
            client = MagicMock()
            MockClient.return_value.__enter__ = MagicMock(return_value=client)
            MockClient.return_value.__exit__ = MagicMock(return_value=False)
            client.request.return_value = error_resp

            result = svc.sync_item_investments("user-1", "item-1")

        assert result["status"] == "error"


# ---------------------------------------------------------------------------
# Sync All Items tests
# ---------------------------------------------------------------------------


class TestSyncAllItems:
    def test_sync_all_processes_users(self) -> None:
        db = _FakeDB()
        svc = PluggyService(settings=_settings(), db=db)
        svc._api_key = "valid-key-12345678"
        svc._api_key_expires_at = float("inf")

        # Seed users
        db._collections["users"] = {
            "user-1": {"uid": "user-1"},
            "user-2": {"uid": "user-2"},
        }
        db._collections["users/user-1/pluggy_items"] = {
            "item-1": {"item_id": "item-1", "status": "connected"},
        }
        # user-2 has no items

        item_resp = _mock_response(200, {"id": "item-1", "status": "UPDATED"})
        inv_resp = _mock_response(200, {"results": [], "totalPages": 1})

        call_count = 0

        with _patch_httpx() as MockClient:
            client = MagicMock()
            MockClient.return_value.__enter__ = MagicMock(return_value=client)
            MockClient.return_value.__exit__ = MagicMock(return_value=False)

            def side_effect(method, path, **kwargs):
                nonlocal call_count
                call_count += 1
                if call_count == 1:
                    return item_resp
                return inv_resp

            client.request.side_effect = side_effect

            result = svc.sync_all_items()

        assert result["users_processed"] == 1
        assert result["items_synced"] == 1
        assert result["items_errored"] == 0


# ---------------------------------------------------------------------------
# Sync Router tests
# ---------------------------------------------------------------------------


class TestSyncRouter:
    def test_sync_item_endpoint(self) -> None:
        from unittest.mock import patch as mock_patch

        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app, raise_server_exceptions=False)

        with (
            mock_patch("app.api.v1.pluggy_router._get_pluggy_service") as mock_svc_fn,
            mock_patch("app.api.deps.verify_access_token") as mock_verify,
        ):
            mock_verify.return_value = MagicMock(
                uid="user-1", email="u@x.com", role="trader",
                subscription="active", must_change_password=False, claims={},
            )
            mock_svc = MagicMock()
            # Mock _get_db to return a fake item
            fake_doc = MagicMock()
            fake_doc.exists = True
            fake_doc.to_dict.return_value = {"item_id": "item-1", "status": "connected"}
            fake_ref = MagicMock()
            fake_ref.get.return_value = fake_doc
            fake_db = MagicMock()
            chain = fake_db.collection.return_value.document.return_value
            chain.collection.return_value.document.return_value = fake_ref
            mock_svc._get_db.return_value = fake_db
            mock_svc.sync_item_investments.return_value = {
                "investments_count": 3,
                "transactions_count": 10,
                "status": "success",
            }
            mock_svc_fn.return_value = mock_svc

            resp = client.post(
                "/api/v1/pluggy/items/item-1/sync",
                headers={"Authorization": "Bearer fake-token", "Origin": "http://localhost:3000"},
            )

        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["investments_count"] == 3
        assert data["status"] == "success"

    def test_sync_all_requires_secret(self) -> None:
        from unittest.mock import patch as mock_patch

        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app, raise_server_exceptions=False)

        with mock_patch("app.api.v1.pluggy_router.get_settings") as mock_settings:
            mock_settings.return_value = MagicMock(pluggy_sync_secret="my-secret")

            # No header → 401
            resp = client.post(
                "/api/v1/pluggy/sync-all",
                headers={"Origin": "http://localhost:3000"},
            )

        assert resp.status_code == 401

    def test_sync_all_with_valid_secret(self) -> None:
        from unittest.mock import patch as mock_patch

        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app, raise_server_exceptions=False)

        with (
            mock_patch("app.api.v1.pluggy_router._get_pluggy_service") as mock_svc_fn,
            mock_patch("app.api.v1.pluggy_router.get_settings") as mock_settings,
        ):
            mock_settings.return_value = MagicMock(pluggy_sync_secret="my-secret")
            mock_svc = MagicMock()
            mock_svc.sync_all_items.return_value = {
                "users_processed": 5,
                "items_synced": 8,
                "items_errored": 1,
            }
            mock_svc_fn.return_value = mock_svc

            resp = client.post(
                "/api/v1/pluggy/sync-all",
                headers={"X-Sync-Secret": "my-secret", "Origin": "http://localhost:3000"},
            )

        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["users_processed"] == 5
        assert data["items_synced"] == 8

    def test_sync_item_rate_limited(self) -> None:
        from datetime import UTC, datetime
        from unittest.mock import patch as mock_patch

        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app, raise_server_exceptions=False)

        with (
            mock_patch("app.api.v1.pluggy_router._get_pluggy_service") as mock_svc_fn,
            mock_patch("app.api.deps.verify_access_token") as mock_verify,
        ):
            mock_verify.return_value = MagicMock(
                uid="user-1", email="u@x.com", role="trader",
                subscription="active", must_change_password=False, claims={},
            )
            mock_svc = MagicMock()
            # Mock _get_db to return item with recent last_manual_sync_at
            fake_doc = MagicMock()
            fake_doc.exists = True
            fake_doc.to_dict.return_value = {
                "item_id": "item-1",
                "status": "connected",
                "last_manual_sync_at": datetime.now(UTC).isoformat(),
            }
            fake_ref = MagicMock()
            fake_ref.get.return_value = fake_doc
            fake_db = MagicMock()
            chain = fake_db.collection.return_value.document.return_value
            chain.collection.return_value.document.return_value = fake_ref
            mock_svc._get_db.return_value = fake_db
            mock_svc_fn.return_value = mock_svc

            resp = client.post(
                "/api/v1/pluggy/items/item-1/sync",
                headers={"Authorization": "Bearer fake-token", "Origin": "http://localhost:3000"},
            )

        assert resp.status_code == 429


# ---------------------------------------------------------------------------
# Read-only query tests (Story 10.4)
# ---------------------------------------------------------------------------


class TestListInvestments:
    def test_list_active_investments(self) -> None:
        db = _FakeDB()
        svc = PluggyService(settings=_settings(), db=db)

        db._collections["users/user-1/investments"] = {
            "inv-1": {"investment_id": "inv-1", "name": "CDB", "status": "ACTIVE", "balance": 1000},
            "inv-2": {"investment_id": "inv-2", "name": "LCI", "status": "TOTAL_WITHDRAWAL", "balance": 0},
        }

        # _FakeCollection.where filters by == not !=, so let's test the method directly
        # The service uses .where("status", "==", "ACTIVE")
        result = svc.list_investments("user-1")
        assert len(result) == 1
        assert result[0]["name"] == "CDB"

    def test_list_investments_empty(self) -> None:
        db = _FakeDB()
        svc = PluggyService(settings=_settings(), db=db)
        result = svc.list_investments("user-1")
        assert result == []


class TestListTransactions:
    def test_list_all_transactions(self) -> None:
        db = _FakeDB()
        svc = PluggyService(settings=_settings(), db=db)

        db._collections["users/user-1/investment_transactions"] = {
            "txn-1": {"type": "BUY", "amount": 500, "date": "2026-03-10", "item_id": "item-1"},
            "txn-2": {"type": "SELL", "amount": 200, "date": "2026-03-12", "item_id": "item-2"},
        }

        result = svc.list_transactions("user-1")
        assert len(result) == 2
        # Should be sorted by date desc
        assert result[0]["date"] == "2026-03-12"

    def test_list_transactions_filter_by_item(self) -> None:
        db = _FakeDB()
        svc = PluggyService(settings=_settings(), db=db)

        db._collections["users/user-1/investment_transactions"] = {
            "txn-1": {"type": "BUY", "amount": 500, "date": "2026-03-10", "item_id": "item-1"},
            "txn-2": {"type": "SELL", "amount": 200, "date": "2026-03-12", "item_id": "item-2"},
        }

        result = svc.list_transactions("user-1", item_id="item-1")
        assert len(result) == 1
        assert result[0]["item_id"] == "item-1"


class TestPortfolioSummary:
    def test_summary_with_investments(self) -> None:
        db = _FakeDB()
        svc = PluggyService(settings=_settings(), db=db)

        db._collections["users/user-1/investments"] = {
            "inv-1": {
                "investment_id": "inv-1", "name": "CDB", "type": "FIXED_INCOME",
                "status": "ACTIVE", "balance": 1000, "institution_name": "BB",
            },
            "inv-2": {
                "investment_id": "inv-2", "name": "Acoes", "type": "EQUITY",
                "status": "ACTIVE", "balance": 2000, "institution_name": "XP",
            },
        }

        result = svc.get_portfolio_summary("user-1")
        assert result["total_balance"] == 3000
        assert result["institutions_count"] == 2
        assert result["investments_count"] == 2
        assert len(result["by_type"]) == 2

    def test_summary_empty(self) -> None:
        db = _FakeDB()
        svc = PluggyService(settings=_settings(), db=db)

        result = svc.get_portfolio_summary("user-1")
        assert result["total_balance"] == 0
        assert result["investments_count"] == 0


# ---------------------------------------------------------------------------
# Read-only Router tests (Story 10.4)
# ---------------------------------------------------------------------------


class TestReadOnlyRouter:
    def test_list_investments_endpoint(self) -> None:
        from unittest.mock import patch as mock_patch

        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app, raise_server_exceptions=False)

        with (
            mock_patch("app.api.v1.pluggy_router._get_pluggy_service") as mock_svc_fn,
            mock_patch("app.api.deps.verify_access_token") as mock_verify,
        ):
            mock_verify.return_value = MagicMock(
                uid="user-1", email="u@x.com", role="trader",
                subscription="active", must_change_password=False, claims={},
            )
            mock_svc = MagicMock()
            mock_svc.list_investments.return_value = [
                {
                    "investment_id": "inv-1", "item_id": "item-1",
                    "name": "CDB BB", "type": "FIXED_INCOME",
                    "balance": 1000, "amount": 900,
                },
            ]
            mock_svc_fn.return_value = mock_svc

            resp = client.get(
                "/api/v1/pluggy/investments",
                headers={"Authorization": "Bearer fake-token"},
            )

        assert resp.status_code == 200
        invs = resp.json()["data"]["investments"]
        assert len(invs) == 1
        assert invs[0]["name"] == "CDB BB"

    def test_list_transactions_endpoint(self) -> None:
        from unittest.mock import patch as mock_patch

        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app, raise_server_exceptions=False)

        with (
            mock_patch("app.api.v1.pluggy_router._get_pluggy_service") as mock_svc_fn,
            mock_patch("app.api.deps.verify_access_token") as mock_verify,
        ):
            mock_verify.return_value = MagicMock(
                uid="user-1", email="u@x.com", role="trader",
                subscription="active", must_change_password=False, claims={},
            )
            mock_svc = MagicMock()
            mock_svc.list_transactions.return_value = [
                {
                    "transaction_id": "txn-1", "investment_id": "inv-1",
                    "item_id": "item-1", "type": "BUY",
                    "amount": 500, "date": "2026-03-10",
                },
            ]
            mock_svc_fn.return_value = mock_svc

            resp = client.get(
                "/api/v1/pluggy/transactions?period=30d",
                headers={"Authorization": "Bearer fake-token"},
            )

        assert resp.status_code == 200
        txns = resp.json()["data"]["transactions"]
        assert len(txns) == 1
        assert txns[0]["type"] == "BUY"

    def test_portfolio_summary_endpoint(self) -> None:
        from unittest.mock import patch as mock_patch

        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app, raise_server_exceptions=False)

        with (
            mock_patch("app.api.v1.pluggy_router._get_pluggy_service") as mock_svc_fn,
            mock_patch("app.api.deps.verify_access_token") as mock_verify,
        ):
            mock_verify.return_value = MagicMock(
                uid="user-1", email="u@x.com", role="trader",
                subscription="active", must_change_password=False, claims={},
            )
            mock_svc = MagicMock()
            mock_svc.get_portfolio_summary.return_value = {
                "total_balance": 5000,
                "by_type": [
                    {"type": "FIXED_INCOME", "label": "Renda Fixa", "balance": 3000, "count": 2},
                    {"type": "EQUITY", "label": "Acoes", "balance": 2000, "count": 1},
                ],
                "institutions_count": 2,
                "investments_count": 3,
            }
            mock_svc_fn.return_value = mock_svc

            resp = client.get(
                "/api/v1/pluggy/portfolio/summary",
                headers={"Authorization": "Bearer fake-token"},
            )

        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["total_balance"] == 5000
        assert len(data["by_type"]) == 2
        assert data["institutions_count"] == 2


class TestPortfolioMacrothemes:
    def _make_service(self, investments: list[dict]) -> PluggyService:
        fake_db = _FakeDB()
        inv_store = fake_db._collections.setdefault("users/user-1/investments", {})
        for i, inv in enumerate(investments):
            inv_store[f"inv-{i}"] = inv
        return PluggyService(settings=_settings(), db=fake_db)

    def test_returns_macrothemes_from_investments(self) -> None:
        svc = self._make_service([
            {"type": "EQUITY", "status": "ACTIVE", "balance": 1000},
            {"type": "FIXED_INCOME", "status": "ACTIVE", "balance": 2000},
        ])
        result = svc.get_portfolio_macrothemes("user-1")
        assert set(result) == {"equities", "fixed-income"}

    def test_returns_empty_when_no_investments(self) -> None:
        svc = self._make_service([])
        result = svc.get_portfolio_macrothemes("user-1")
        assert result == []

    def test_ignores_unknown_types(self) -> None:
        svc = self._make_service([
            {"type": "UNKNOWN_TYPE", "status": "ACTIVE", "balance": 500},
        ])
        result = svc.get_portfolio_macrothemes("user-1")
        assert result == []


class TestPluggyBalanceCents:
    def _make_service(self, investments: list[dict]) -> PluggyService:
        fake_db = _FakeDB()
        inv_store = fake_db._collections.setdefault("users/user-1/investments", {})
        for i, inv in enumerate(investments):
            inv_store[f"inv-{i}"] = inv
        return PluggyService(settings=_settings(), db=fake_db)

    def test_returns_balance_in_cents(self) -> None:
        svc = self._make_service([
            {"type": "EQUITY", "status": "ACTIVE", "balance": 1000.50},
            {"type": "FIXED_INCOME", "status": "ACTIVE", "balance": 2000},
        ])
        result = svc.get_pluggy_balance_cents("user-1")
        assert result == 300050

    def test_returns_none_when_no_investments(self) -> None:
        svc = self._make_service([])
        result = svc.get_pluggy_balance_cents("user-1")
        assert result is None
