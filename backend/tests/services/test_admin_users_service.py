from __future__ import annotations

from unittest.mock import MagicMock, PropertyMock

import pytest

from app.core.exceptions import AppException
from app.services.admin_users_service import AdminUsersService


def _make_user_doc(
    uid: str,
    *,
    email: str = "",
    name: str = "",
    role: str = "trader",
    trader_level: str = "iniciante",
    subscription_status: str = "active",
    is_active: bool = True,
    created_at: str = "2026-01-01T00:00:00+00:00",
) -> dict:
    return {
        "email": email or f"{uid}@test.com",
        "user_name": name or uid,
        "role": role,
        "trader_level": trader_level,
        "subscription_status": subscription_status,
        "is_active": is_active,
        "created_at": created_at,
        "updated_at": created_at,
        "xp": 0,
        "rank": "",
    }


def _create_mock_db(users: dict[str, dict]) -> MagicMock:
    db = MagicMock()

    user_docs = []
    doc_map: dict[str, MagicMock] = {}
    for uid, data in users.items():
        doc = MagicMock()
        doc.id = uid
        doc.to_dict.return_value = data
        user_docs.append(doc)

        single_doc = MagicMock()
        single_doc.get.return_value = doc
        type(doc).exists = PropertyMock(return_value=True)
        doc_map[uid] = doc

    collection_mock = MagicMock()
    collection_mock.stream.return_value = iter(user_docs)

    def document_handler(uid: str):
        mock_ref = MagicMock()
        if uid in doc_map:
            mock_ref.get.return_value = doc_map[uid]
        else:
            not_found = MagicMock()
            type(not_found).exists = PropertyMock(return_value=False)
            not_found.to_dict.return_value = {}
            mock_ref.get.return_value = not_found
        return mock_ref

    collection_mock.document = document_handler

    def collection_handler(name: str):
        if name == "users":
            return collection_mock
        return MagicMock()

    db.collection = collection_handler
    return db


def _create_mock_auth(users_claims: dict[str, dict] | None = None) -> MagicMock:
    users_claims = users_claims or {}
    auth_client = MagicMock()

    def get_user(uid: str):
        mock_user = MagicMock()
        mock_user.uid = uid
        mock_user.custom_claims = users_claims.get(uid, {"role": "trader", "subscription": "active"})
        return mock_user

    auth_client.get_user = get_user
    return auth_client


class TestListUsers:
    def test_empty_database(self) -> None:
        db = _create_mock_db({})
        service = AdminUsersService(db_client=db, auth_client=_create_mock_auth())
        result = service.list_users()

        assert result["users"] == []
        assert result["pagination"]["total"] == 0
        assert result["pagination"]["page"] == 1

    def test_returns_all_users(self) -> None:
        users = {
            "u1": _make_user_doc("u1"),
            "u2": _make_user_doc("u2"),
        }
        db = _create_mock_db(users)
        service = AdminUsersService(db_client=db, auth_client=_create_mock_auth())
        result = service.list_users()

        assert result["pagination"]["total"] == 2
        assert len(result["users"]) == 2

    def test_filter_by_role(self) -> None:
        users = {
            "u1": _make_user_doc("u1", role="admin"),
            "u2": _make_user_doc("u2", role="trader"),
        }
        db = _create_mock_db(users)
        service = AdminUsersService(db_client=db, auth_client=_create_mock_auth())
        result = service.list_users(role="admin")

        assert result["pagination"]["total"] == 1
        assert result["users"][0]["uid"] == "u1"

    def test_filter_by_level(self) -> None:
        users = {
            "u1": _make_user_doc("u1", trader_level="avancado"),
            "u2": _make_user_doc("u2", trader_level="iniciante"),
        }
        db = _create_mock_db(users)
        service = AdminUsersService(db_client=db, auth_client=_create_mock_auth())
        result = service.list_users(level="avancado")

        assert result["pagination"]["total"] == 1

    def test_filter_by_subscription_status(self) -> None:
        users = {
            "u1": _make_user_doc("u1", subscription_status="active"),
            "u2": _make_user_doc("u2", subscription_status="cancelled"),
        }
        db = _create_mock_db(users)
        service = AdminUsersService(db_client=db, auth_client=_create_mock_auth())
        result = service.list_users(status="cancelled")

        assert result["pagination"]["total"] == 1
        assert result["users"][0]["uid"] == "u2"

    def test_search_by_name(self) -> None:
        users = {
            "u1": _make_user_doc("u1", name="Alex Silva"),
            "u2": _make_user_doc("u2", name="Bruno Costa"),
        }
        db = _create_mock_db(users)
        service = AdminUsersService(db_client=db, auth_client=_create_mock_auth())
        result = service.list_users(search="alex")

        assert result["pagination"]["total"] == 1
        assert result["users"][0]["name"] == "Alex Silva"

    def test_search_by_email(self) -> None:
        users = {
            "u1": _make_user_doc("u1", email="alex@example.com"),
            "u2": _make_user_doc("u2", email="bruno@example.com"),
        }
        db = _create_mock_db(users)
        service = AdminUsersService(db_client=db, auth_client=_create_mock_auth())
        result = service.list_users(search="alex@")

        assert result["pagination"]["total"] == 1

    def test_pagination(self) -> None:
        users = {f"u{i}": _make_user_doc(f"u{i}") for i in range(5)}
        db = _create_mock_db(users)
        service = AdminUsersService(db_client=db, auth_client=_create_mock_auth())
        result = service.list_users(page=1, page_size=2)

        assert len(result["users"]) == 2
        assert result["pagination"]["total"] == 5
        assert result["pagination"]["total_pages"] == 3
        assert result["pagination"]["has_next"] is True

    def test_pagination_last_page(self) -> None:
        users = {f"u{i}": _make_user_doc(f"u{i}") for i in range(5)}
        db = _create_mock_db(users)
        service = AdminUsersService(db_client=db, auth_client=_create_mock_auth())
        result = service.list_users(page=3, page_size=2)

        assert len(result["users"]) == 1
        assert result["pagination"]["has_next"] is False


class TestGetUser:
    def test_returns_user_with_auth_claims(self) -> None:
        users = {"u1": _make_user_doc("u1")}
        db = _create_mock_db(users)
        auth_client = _create_mock_auth({"u1": {"role": "admin", "subscription": "active"}})
        service = AdminUsersService(db_client=db, auth_client=auth_client)
        result = service.get_user("u1")

        assert result["uid"] == "u1"
        assert result["role"] == "admin"
        assert result["auth_subscription"] == "active"

    def test_user_not_found(self) -> None:
        db = _create_mock_db({})
        service = AdminUsersService(db_client=db, auth_client=_create_mock_auth())

        with pytest.raises(AppException) as exc_info:
            service.get_user("nonexistent")
        assert exc_info.value.code == "NOT_FOUND"


class TestUpdateUserRole:
    def test_updates_role_successfully(self) -> None:
        users = {"u1": _make_user_doc("u1")}
        db = _create_mock_db(users)
        auth_client = _create_mock_auth({"u1": {"role": "trader", "subscription": "active"}})
        service = AdminUsersService(db_client=db, auth_client=auth_client)
        result = service.update_user_role("u1", "admin", admin_uid="admin-1")

        auth_client.set_custom_user_claims.assert_called_once()
        assert result["uid"] == "u1"

    def test_rejects_invalid_role(self) -> None:
        db = _create_mock_db({})
        service = AdminUsersService(db_client=db, auth_client=_create_mock_auth())

        with pytest.raises(AppException) as exc_info:
            service.update_user_role("u1", "superadmin", admin_uid="admin-1")
        assert exc_info.value.code == "VALIDATION_ERROR"

    def test_admin_cannot_change_own_role(self) -> None:
        users = {"admin-1": _make_user_doc("admin-1")}
        db = _create_mock_db(users)
        service = AdminUsersService(db_client=db, auth_client=_create_mock_auth())

        with pytest.raises(AppException) as exc_info:
            service.update_user_role("admin-1", "trader", admin_uid="admin-1")
        assert exc_info.value.code == "VALIDATION_ERROR"

    def test_user_not_found_in_auth(self) -> None:
        db = _create_mock_db({})
        auth_client = MagicMock()
        auth_client.get_user.side_effect = Exception("not found")
        service = AdminUsersService(db_client=db, auth_client=auth_client)

        with pytest.raises(AppException) as exc_info:
            service.update_user_role("u1", "admin", admin_uid="admin-1")
        assert exc_info.value.code == "NOT_FOUND"


class TestToggleUserStatus:
    def test_deactivate_user(self) -> None:
        users = {"u1": _make_user_doc("u1")}
        db = _create_mock_db(users)
        auth_client = _create_mock_auth({"u1": {"role": "trader", "subscription": "active"}})
        service = AdminUsersService(db_client=db, auth_client=auth_client)
        result = service.toggle_user_status("u1", is_active=False, admin_uid="admin-1")

        auth_client.set_custom_user_claims.assert_called_once()
        assert result["uid"] == "u1"

    def test_admin_cannot_deactivate_self(self) -> None:
        users = {"admin-1": _make_user_doc("admin-1")}
        db = _create_mock_db(users)
        service = AdminUsersService(db_client=db, auth_client=_create_mock_auth())

        with pytest.raises(AppException) as exc_info:
            service.toggle_user_status("admin-1", is_active=False, admin_uid="admin-1")
        assert exc_info.value.code == "VALIDATION_ERROR"

    def test_user_not_found(self) -> None:
        db = _create_mock_db({})
        service = AdminUsersService(db_client=db, auth_client=_create_mock_auth())

        with pytest.raises(AppException) as exc_info:
            service.toggle_user_status("nonexistent", is_active=False, admin_uid="admin-1")
        assert exc_info.value.code == "NOT_FOUND"
