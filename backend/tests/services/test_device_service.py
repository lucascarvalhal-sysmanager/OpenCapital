from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest

from app.core.config import Settings
from app.core.exceptions import AppException
from app.services.device_service import (
    DeviceService,
    generate_fingerprint,
    parse_device_name,
)


# ------------------------------------------------------------------
# Fakes
# ------------------------------------------------------------------


class FakeDoc:
    def __init__(self, doc_id: str, data: dict, ref=None):
        self._id = doc_id
        self._data = data
        self._exists = True
        self.reference = ref

    @property
    def id(self):
        return self._id

    @property
    def exists(self):
        return self._exists

    def to_dict(self):
        return dict(self._data)


class FakeDocRef:
    def __init__(self, doc_id: str, store: dict):
        self.id = doc_id
        self._store = store

    def set(self, data: dict, **kwargs):
        self._store[self.id] = dict(data)

    def get(self):
        if self.id in self._store:
            return FakeDoc(self.id, self._store[self.id], ref=self)
        doc = FakeDoc(self.id, {}, ref=self)
        doc._exists = False
        return doc

    def update(self, data: dict):
        if self.id in self._store:
            self._store[self.id].update(data)

    def delete(self):
        self._store.pop(self.id, None)


class FakeSubCollection:
    _auto = 0

    def __init__(self, store: dict):
        self._store = store

    def document(self, doc_id: str | None = None):
        if doc_id is None:
            FakeSubCollection._auto += 1
            doc_id = f"auto-{FakeSubCollection._auto}"
        return FakeDocRef(doc_id, self._store)

    def where(self, *args, **kwargs):
        return self

    def order_by(self, *args, **kwargs):
        return self

    def stream(self):
        for doc_id, data in list(self._store.items()):
            ref = FakeDocRef(doc_id, self._store)
            yield FakeDoc(doc_id, data, ref=ref)

    def get(self):
        return list(self.stream())

    def limit(self, n):
        return self


class FakeDocProxy:
    """Proxy for db.collection("users").document(uid) that supports .collection("devices")."""

    def __init__(self, devices_store: dict):
        self._devices_store = devices_store

    def collection(self, name: str):
        return FakeSubCollection(self._devices_store)


class FakeCollectionProxy:
    """Proxy for db.collection("users") that returns FakeDocProxy."""

    def __init__(self, devices_store: dict):
        self._devices_store = devices_store

    def document(self, doc_id: str):
        return FakeDocProxy(self._devices_store)


class FakeDB:
    def __init__(self):
        self.devices: dict[str, dict] = {}

    def collection(self, name: str):
        return FakeCollectionProxy(self.devices)


def _make_settings(**overrides) -> Settings:
    defaults = {
        "firebase_credentials_json": None,
        "sendgrid_api_key": "SG.test",
        "sendgrid_from_email": "test@test.com",
        "sendgrid_device_alert_template_id": "d-device",
    }
    defaults.update(overrides)
    return Settings(**defaults)


def _make_service(devices=None):
    fake_db = FakeDB()
    if devices:
        fake_db.devices = dict(devices)
    mock_sg = MagicMock()
    svc = DeviceService(settings=_make_settings(), db_client=fake_db, sendgrid_service=mock_sg)
    return svc, fake_db, mock_sg


# ------------------------------------------------------------------
# Helper functions
# ------------------------------------------------------------------


class TestHelpers:
    def test_generate_fingerprint_deterministic(self):
        fp1 = generate_fingerprint("Mozilla/5.0 Chrome", "uuid-123")
        fp2 = generate_fingerprint("Mozilla/5.0 Chrome", "uuid-123")
        assert fp1 == fp2
        assert len(fp1) == 64  # SHA-256 hex

    def test_generate_fingerprint_different_inputs(self):
        fp1 = generate_fingerprint("Chrome", "uuid-1")
        fp2 = generate_fingerprint("Firefox", "uuid-1")
        assert fp1 != fp2

    def test_parse_device_name_chrome_windows(self):
        ua = "Mozilla/5.0 (Windows NT 10.0) AppleWebKit/537.36 Chrome/120.0"
        assert parse_device_name(ua) == "Chrome - Windows"

    def test_parse_device_name_safari_iphone(self):
        ua = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0) AppleWebKit/605.1 Safari/604.1"
        assert parse_device_name(ua) == "Safari - iPhone"

    def test_parse_device_name_edge_mac(self):
        ua = "Mozilla/5.0 (Macintosh; Intel Mac OS X) Chrome/120.0 Edg/120.0"
        assert parse_device_name(ua) == "Edge - Mac"


# ------------------------------------------------------------------
# check_device
# ------------------------------------------------------------------


class TestCheckDevice:
    def test_known_device_updates_last_seen(self):
        fp = generate_fingerprint("Chrome UA", "dev-1")
        svc, db, _ = _make_service(devices={
            "existing-dev": {
                "deviceName": "Chrome - Windows",
                "deviceFingerprint": fp,
                "userAgent": "Chrome UA",
                "ipAddress": "1.2.3.4",
                "isAuthorized": True,
                "lastSeenAt": "2026-01-01T00:00:00",
                "createdAt": "2026-01-01T00:00:00",
            }
        })

        result = svc.check_device("uid-1", "dev-1", "Chrome UA", "5.6.7.8")
        assert result.status == "known"
        assert db.devices["existing-dev"]["ipAddress"] == "5.6.7.8"

    def test_new_device_under_limit_registers(self):
        svc, db, mock_sg = _make_service()
        result = svc.check_device(
            "uid-1", "new-dev", "Chrome UA", "1.2.3.4",
            user_email="user@test.com",
        )
        assert result.status == "registered"
        assert result.device is not None
        assert len(db.devices) == 1

    def test_new_device_sends_alert_email(self):
        svc, _, mock_sg = _make_service()
        svc.check_device(
            "uid-1", "new-dev", "Chrome UA", "1.2.3.4",
            user_email="user@test.com", user_name="Alex",
        )
        mock_sg.send_device_alert_email.assert_called_once()

    def test_new_device_at_limit_blocked(self):
        fp1 = generate_fingerprint("Chrome", "dev-1")
        fp2 = generate_fingerprint("Firefox", "dev-2")
        svc, _, _ = _make_service(devices={
            "dev-a": {
                "deviceFingerprint": fp1, "isAuthorized": True,
                "deviceName": "Chrome", "userAgent": "Chrome",
                "ipAddress": "1.1.1.1", "lastSeenAt": "", "createdAt": "",
            },
            "dev-b": {
                "deviceFingerprint": fp2, "isAuthorized": True,
                "deviceName": "Firefox", "userAgent": "Firefox",
                "ipAddress": "2.2.2.2", "lastSeenAt": "", "createdAt": "",
            },
        })

        result = svc.check_device("uid-1", "new-dev", "Safari UA", "3.3.3.3")
        assert result.status == "blocked"
        assert len(result.devices) == 2


# ------------------------------------------------------------------
# revoke_device
# ------------------------------------------------------------------


class TestRevokeDevice:
    def test_revoke_success(self):
        fp_other = generate_fingerprint("Firefox", "dev-2")
        svc, db, _ = _make_service(devices={
            "target-dev": {
                "deviceFingerprint": fp_other,
                "deviceName": "Firefox",
                "isAuthorized": True,
                "userAgent": "Firefox", "ipAddress": "", "lastSeenAt": "", "createdAt": "",
            }
        })

        current_fp = generate_fingerprint("Chrome", "my-dev")
        svc.revoke_device("uid-1", "target-dev", current_fp)
        assert "target-dev" not in db.devices

    def test_revoke_current_device_blocked(self):
        fp = generate_fingerprint("Chrome", "my-dev")
        svc, _, _ = _make_service(devices={
            "my-device": {
                "deviceFingerprint": fp,
                "deviceName": "Chrome",
                "isAuthorized": True,
                "userAgent": "Chrome", "ipAddress": "", "lastSeenAt": "", "createdAt": "",
            }
        })

        with pytest.raises(AppException) as exc:
            svc.revoke_device("uid-1", "my-device", fp)
        assert exc.value.code == "CANNOT_REVOKE_CURRENT_DEVICE"

    def test_revoke_not_found(self):
        svc, _, _ = _make_service()
        with pytest.raises(AppException) as exc:
            svc.revoke_device("uid-1", "nonexistent", "fp")
        assert exc.value.code == "DEVICE_NOT_FOUND"
