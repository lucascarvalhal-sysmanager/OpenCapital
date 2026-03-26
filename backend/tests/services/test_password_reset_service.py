from __future__ import annotations

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.core.config import Settings
from app.core.exceptions import AppException
from app.services.password_reset_service import PasswordResetService

# ------------------------------------------------------------------
# Fakes
# ------------------------------------------------------------------


class FakeAuthClient:
    class UserNotFoundError(Exception):
        pass

    def __init__(self) -> None:
        self.by_email: dict[str, SimpleNamespace] = {}
        self.password_updates: list[tuple[str, str]] = []

    def get_user_by_email(self, email: str):
        user = self.by_email.get(email)
        if not user:
            raise self.UserNotFoundError()
        return user

    def update_user(self, uid: str, *, password: str):
        self.password_updates.append((uid, password))


class FakeDoc:
    def __init__(self, path: str, store: dict[str, dict]):
        self.path = path
        self.store = store
        self._exists = path in store

    @property
    def exists(self):
        return self._exists

    def to_dict(self):
        return dict(self.store.get(self.path, {}))


class FakeDocRef:
    def __init__(self, path: str, store: dict[str, dict]):
        self.path = path
        self.store = store

    def set(self, data: dict, merge: bool = False):
        if merge:
            current = self.store.get(self.path, {})
            self.store[self.path] = {**current, **data}
        else:
            self.store[self.path] = dict(data)

    def get(self):
        return FakeDoc(self.path, self.store)

    def update(self, data: dict):
        current = self.store.get(self.path, {})
        current.update(data)
        self.store[self.path] = current


class FakeCollection:
    def __init__(self, prefix: str, store: dict[str, dict]):
        self.prefix = prefix
        self.store = store

    def document(self, doc_id: str):
        return FakeDocRef(f"{self.prefix}/{doc_id}", self.store)


class FakeDB:
    def __init__(self) -> None:
        self.store: dict[str, dict] = {}

    def collection(self, name: str):
        return FakeCollection(name, self.store)


def _make_settings(**overrides) -> Settings:
    defaults = {
        "frontend_url": "https://app.example.com",
        "firebase_credentials_json": None,
        "sendgrid_api_key": "SG.test-key",
        "sendgrid_from_email": "noreply@test.com",
        "sendgrid_reset_template_id": "d-reset456",
    }
    defaults.update(overrides)
    return Settings(**defaults)


def _make_service(
    auth_client=None, db=None, sg_service=None
) -> tuple[PasswordResetService, FakeAuthClient, FakeDB, MagicMock]:
    auth_cl = auth_client or FakeAuthClient()
    fake_db = db or FakeDB()
    mock_sg = sg_service or MagicMock()

    svc = PasswordResetService(
        settings=_make_settings(),
        auth_client=auth_cl,
        db_client=fake_db,
        sendgrid_service=mock_sg,
    )
    return svc, auth_cl, fake_db, mock_sg


# ------------------------------------------------------------------
# request_reset
# ------------------------------------------------------------------


class TestRequestReset:
    def test_existing_email_creates_token_and_sends_email(self):
        svc, auth_cl, db, mock_sg = _make_service()
        auth_cl.by_email["user@test.com"] = SimpleNamespace(
            uid="uid-1", display_name="Test User"
        )

        svc.request_reset("user@test.com")

        # Token stored in Firestore
        token_docs = [
            (k, v) for k, v in db.store.items()
            if k.startswith("password_reset_tokens/")
        ]
        assert len(token_docs) == 1
        key, data = token_docs[0]
        assert data["email"] == "user@test.com"
        assert data["user_uid"] == "uid-1"
        assert data["status"] == "pending"
        assert data["used_at"] is None

        # Email sent via SendGrid
        mock_sg.send_password_reset_email.assert_called_once()
        call_kwargs = mock_sg.send_password_reset_email.call_args[1]
        assert call_kwargs["email"] == "user@test.com"
        assert "reset-password?token=" in call_kwargs["reset_link"]
        assert call_kwargs["user_name"] == "Test User"

    def test_nonexistent_email_does_not_raise(self):
        svc, _, db, mock_sg = _make_service()

        # Should NOT raise — enumeration prevention
        svc.request_reset("unknown@test.com")

        # No token stored
        assert len(db.store) == 0
        # No email sent
        mock_sg.send_password_reset_email.assert_not_called()

    def test_email_send_failure_raises_app_exception(self):
        svc, auth_cl, _, mock_sg = _make_service()
        auth_cl.by_email["user@test.com"] = SimpleNamespace(
            uid="uid-1", display_name="User"
        )
        mock_sg.send_password_reset_email.side_effect = ConnectionError("fail")

        with pytest.raises(AppException) as exc_info:
            svc.request_reset("user@test.com")
        assert exc_info.value.code == "EMAIL_SEND_FAILED"


# ------------------------------------------------------------------
# validate_token
# ------------------------------------------------------------------


class TestValidateToken:
    def test_valid_token(self):
        svc, _, db, _ = _make_service()
        now = datetime.now(UTC)
        db.store["password_reset_tokens/abc123"] = {
            "email": "user@test.com",
            "user_uid": "uid-1",
            "status": "pending",
            "created_at": now.isoformat(),
            "expires_at": (now + timedelta(hours=1)).isoformat(),
            "used_at": None,
        }

        result = svc.validate_token("abc123")
        assert result["valid"] is True

    def test_expired_token(self):
        svc, _, db, _ = _make_service()
        past = datetime.now(UTC) - timedelta(hours=2)
        db.store["password_reset_tokens/expired"] = {
            "email": "user@test.com",
            "user_uid": "uid-1",
            "status": "pending",
            "created_at": past.isoformat(),
            "expires_at": (past + timedelta(hours=1)).isoformat(),
            "used_at": None,
        }

        result = svc.validate_token("expired")
        assert result["valid"] is False
        assert result["reason"] == "expired"

    def test_used_token(self):
        svc, _, db, _ = _make_service()
        now = datetime.now(UTC)
        db.store["password_reset_tokens/used"] = {
            "email": "user@test.com",
            "user_uid": "uid-1",
            "status": "used",
            "created_at": now.isoformat(),
            "expires_at": (now + timedelta(hours=1)).isoformat(),
            "used_at": now.isoformat(),
        }

        result = svc.validate_token("used")
        assert result["valid"] is False
        assert result["reason"] == "used"

    def test_not_found_token(self):
        svc, _, _, _ = _make_service()

        result = svc.validate_token("nonexistent")
        assert result["valid"] is False
        assert result["reason"] == "not_found"


# ------------------------------------------------------------------
# reset_password
# ------------------------------------------------------------------


class TestResetPassword:
    def test_valid_token_resets_password(self):
        svc, auth_cl, db, _ = _make_service()
        now = datetime.now(UTC)
        db.store["password_reset_tokens/tok123"] = {
            "email": "user@test.com",
            "user_uid": "uid-1",
            "status": "pending",
            "created_at": now.isoformat(),
            "expires_at": (now + timedelta(hours=1)).isoformat(),
            "used_at": None,
        }

        svc.reset_password("tok123", "newSecure123")

        # Password updated in Firebase
        assert auth_cl.password_updates == [("uid-1", "newSecure123")]

        # Token marked as used
        token_data = db.store["password_reset_tokens/tok123"]
        assert token_data["status"] == "used"
        assert token_data["used_at"] is not None

    def test_expired_token_raises(self):
        svc, auth_cl, db, _ = _make_service()
        past = datetime.now(UTC) - timedelta(hours=2)
        db.store["password_reset_tokens/exp"] = {
            "email": "user@test.com",
            "user_uid": "uid-1",
            "status": "pending",
            "created_at": past.isoformat(),
            "expires_at": (past + timedelta(hours=1)).isoformat(),
            "used_at": None,
        }

        with pytest.raises(AppException) as exc_info:
            svc.reset_password("exp", "newPass123")
        assert exc_info.value.code == "TOKEN_EXPIRED"
        assert auth_cl.password_updates == []

    def test_used_token_raises(self):
        svc, auth_cl, db, _ = _make_service()
        now = datetime.now(UTC)
        db.store["password_reset_tokens/used"] = {
            "email": "user@test.com",
            "user_uid": "uid-1",
            "status": "used",
            "created_at": now.isoformat(),
            "expires_at": (now + timedelta(hours=1)).isoformat(),
            "used_at": now.isoformat(),
        }

        with pytest.raises(AppException) as exc_info:
            svc.reset_password("used", "newPass123")
        assert exc_info.value.code == "TOKEN_ALREADY_USED"
        assert auth_cl.password_updates == []

    def test_nonexistent_token_raises(self):
        svc, auth_cl, _, _ = _make_service()

        with pytest.raises(AppException) as exc_info:
            svc.reset_password("nope", "newPass123")
        assert exc_info.value.code == "INVALID_TOKEN"
        assert auth_cl.password_updates == []

    def test_token_cannot_be_reused(self):
        svc, auth_cl, db, _ = _make_service()
        now = datetime.now(UTC)
        db.store["password_reset_tokens/once"] = {
            "email": "user@test.com",
            "user_uid": "uid-1",
            "status": "pending",
            "created_at": now.isoformat(),
            "expires_at": (now + timedelta(hours=1)).isoformat(),
            "used_at": None,
        }

        # First use — succeeds
        svc.reset_password("once", "firstPass123")
        assert len(auth_cl.password_updates) == 1

        # Second use — fails
        with pytest.raises(AppException) as exc_info:
            svc.reset_password("once", "secondPass123")
        assert exc_info.value.code == "TOKEN_ALREADY_USED"
        assert len(auth_cl.password_updates) == 1
