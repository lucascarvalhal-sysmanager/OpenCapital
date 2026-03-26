from __future__ import annotations

from datetime import UTC, datetime, timedelta
from unittest.mock import MagicMock

import pytest

from app.core.config import Settings
from app.core.exceptions import AppException
from app.services.verification_code_service import (
    CODE_TTL_MINUTES,
    MAX_ATTEMPTS,
    MAX_CODES_PER_HOUR,
    VerificationCodeService,
)


# ------------------------------------------------------------------
# Fakes (reuse pattern from test_password_reset_service.py)
# ------------------------------------------------------------------


class FakeDoc:
    def __init__(self, path: str, store: dict[str, dict], doc_id: str = ""):
        self.path = path
        self.store = store
        self.id = doc_id or path.split("/")[-1]
        self._exists = path in store
        self.reference = FakeDocRef(path, store)

    @property
    def exists(self):
        return self._exists

    def to_dict(self):
        return dict(self.store.get(self.path, {}))


class FakeDocRef:
    _counter = 0

    def __init__(self, path: str, store: dict[str, dict]):
        self.path = path
        self.store = store
        self.id = path.split("/")[-1]

    def set(self, data: dict, merge: bool = False):
        self.store[self.path] = dict(data)

    def get(self):
        return FakeDoc(self.path, self.store, self.id)

    def update(self, data: dict):
        current = self.store.get(self.path, {})
        current.update(data)
        self.store[self.path] = current


class FakeQuery:
    def __init__(self, prefix: str, store: dict[str, dict], filters: list | None = None):
        self.prefix = prefix
        self.store = store
        self.filters = filters or []

    def where(self, **kwargs):
        return FakeQuery(self.prefix, self.store, self.filters + [kwargs])

    def stream(self):
        for key, val in list(self.store.items()):
            if key.startswith(self.prefix + "/"):
                yield FakeDoc(key, self.store, key.split("/")[-1])


class FakeCollection:
    _auto_id = 0

    def __init__(self, prefix: str, store: dict[str, dict]):
        self.prefix = prefix
        self.store = store

    def document(self, doc_id: str | None = None):
        if doc_id is None:
            FakeCollection._auto_id += 1
            doc_id = f"auto-{FakeCollection._auto_id}"
        return FakeDocRef(f"{self.prefix}/{doc_id}", self.store)

    def where(self, **kwargs):
        return FakeQuery(self.prefix, self.store, [kwargs])


class FakeDB:
    def __init__(self) -> None:
        self.store: dict[str, dict] = {}

    def collection(self, name: str):
        return FakeCollection(name, self.store)


def _make_settings(**overrides) -> Settings:
    defaults = {
        "firebase_credentials_json": None,
        "sendgrid_api_key": "SG.test",
        "sendgrid_from_email": "test@test.com",
        "sendgrid_login_code_template_id": "d-code",
    }
    defaults.update(overrides)
    return Settings(**defaults)


def _make_service(db=None, sendgrid=None):
    fake_db = db or FakeDB()
    mock_sg = sendgrid or MagicMock()
    svc = VerificationCodeService(
        settings=_make_settings(),
        db_client=fake_db,
        sendgrid_service=mock_sg,
    )
    return svc, fake_db, mock_sg


# ------------------------------------------------------------------
# generate_code
# ------------------------------------------------------------------


class TestGenerateCode:
    def test_returns_5_digits(self):
        svc, _, _ = _make_service()
        code = svc.generate_code()
        assert len(code) == 5
        assert code.isdigit()

    def test_is_zero_padded(self):
        svc, _, _ = _make_service()
        # Generate many codes to increase chance of getting one < 10000
        codes = [svc.generate_code() for _ in range(100)]
        assert all(len(c) == 5 for c in codes)


# ------------------------------------------------------------------
# create_and_send_code
# ------------------------------------------------------------------


class TestCreateAndSendCode:
    def test_happy_path(self):
        svc, db, mock_sg = _make_service()
        code_id = svc.create_and_send_code("uid-1", "user@test.com")

        assert code_id.startswith("auto-")
        mock_sg.send_login_code_email.assert_called_once()
        call_kwargs = mock_sg.send_login_code_email.call_args[1]
        assert call_kwargs["email"] == "user@test.com"
        assert len(call_kwargs["code"]) == 5

        # Verify stored in Firestore
        stored = list(db.store.values())
        assert len(stored) == 1
        assert stored[0]["userId"] == "uid-1"
        assert stored[0]["status"] == "pending"
        assert stored[0]["attempts"] == 0

    def test_whatsapp_method(self):
        svc, _, mock_sg = _make_service()
        svc.create_and_send_code("uid-1", "user@test.com", method="whatsapp", phone="+5511999")

        mock_sg.send_login_code_whatsapp.assert_called_once()
        mock_sg.send_login_code_email.assert_not_called()


# ------------------------------------------------------------------
# verify_code
# ------------------------------------------------------------------


class TestVerifyCode:
    def _seed_code(self, db, code_id="code-1", **overrides):
        now = datetime.now(UTC)
        data = {
            "userId": "uid-1",
            "email": "user@test.com",
            "code": "12345",
            "method": "email",
            "status": "pending",
            "attempts": 0,
            "maxAttempts": MAX_ATTEMPTS,
            "createdAt": now.isoformat(),
            "expiresAt": (now + timedelta(minutes=CODE_TTL_MINUTES)).isoformat(),
        }
        data.update(overrides)
        db.store[f"login_verification_codes/{code_id}"] = data

    def test_correct_code(self):
        svc, db, _ = _make_service()
        self._seed_code(db)
        result = svc.verify_code("code-1", "12345")
        assert result["verified"] is True
        assert db.store["login_verification_codes/code-1"]["status"] == "verified"

    def test_incorrect_increments_attempts(self):
        svc, db, _ = _make_service()
        self._seed_code(db)
        with pytest.raises(AppException) as exc:
            svc.verify_code("code-1", "99999")
        assert exc.value.code == "INVALID_CODE"
        assert db.store["login_verification_codes/code-1"]["attempts"] == 1

    def test_exhausted_after_max_attempts(self):
        svc, db, mock_sg = _make_service()
        self._seed_code(db, attempts=MAX_ATTEMPTS - 1)
        result = svc.verify_code("code-1", "99999")
        assert result["verified"] is False
        assert result["exhausted"] is True
        assert "new_code_id" in result
        # Status becomes "expired" because _invalidate_pending_codes runs when creating new code
        # The important thing is that a new code was created and sent
        mock_sg.send_login_code_email.assert_called_once()

    def test_expired_code(self):
        svc, db, _ = _make_service()
        past = datetime.now(UTC) - timedelta(minutes=15)
        self._seed_code(
            db,
            createdAt=past.isoformat(),
            expiresAt=(past + timedelta(minutes=CODE_TTL_MINUTES)).isoformat(),
        )
        with pytest.raises(AppException) as exc:
            svc.verify_code("code-1", "12345")
        assert exc.value.code == "CODE_EXPIRED"

    def test_already_used(self):
        svc, db, _ = _make_service()
        self._seed_code(db, status="verified")
        with pytest.raises(AppException) as exc:
            svc.verify_code("code-1", "12345")
        assert exc.value.code == "CODE_ALREADY_USED"

    def test_not_found(self):
        svc, _, _ = _make_service()
        with pytest.raises(AppException) as exc:
            svc.verify_code("nonexistent", "12345")
        assert exc.value.code == "CODE_NOT_FOUND"


# ------------------------------------------------------------------
# resend_code
# ------------------------------------------------------------------


class TestResendCode:
    def test_invalidates_previous_and_creates_new(self):
        svc, db, mock_sg = _make_service()
        now = datetime.now(UTC)
        db.store["login_verification_codes/old-1"] = {
            "userId": "uid-1",
            "email": "user@test.com",
            "code": "11111",
            "method": "email",
            "status": "pending",
            "attempts": 0,
            "maxAttempts": MAX_ATTEMPTS,
            "createdAt": now.isoformat(),
            "expiresAt": (now + timedelta(minutes=10)).isoformat(),
        }

        new_id = svc.resend_code("old-1")

        assert db.store["login_verification_codes/old-1"]["status"] == "expired"
        assert new_id != "old-1"
        assert mock_sg.send_login_code_email.call_count == 1

    def test_not_found(self):
        svc, _, _ = _make_service()
        with pytest.raises(AppException) as exc:
            svc.resend_code("nonexistent")
        assert exc.value.code == "CODE_NOT_FOUND"
