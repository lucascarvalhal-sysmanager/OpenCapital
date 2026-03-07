from __future__ import annotations

from datetime import UTC, datetime

import pytest

from app.core.exceptions import AppException
from app.services.file_service import FileService


class _FakeBlob:
    def __init__(self, *, exists: bool = True) -> None:
        self._exists = exists

    def exists(self) -> bool:
        return self._exists

    def generate_signed_url(self, *, version: str, expiration, method: str, response_disposition: str):
        assert version == "v4"
        assert method == "GET"
        assert "attachment" in response_disposition
        return "https://signed.example.com/file"


class _FakeBucket:
    def __init__(self, *, exists: bool = True) -> None:
        self._exists = exists

    def blob(self, _path: str) -> _FakeBlob:
        return _FakeBlob(exists=self._exists)


def test_generate_signed_download_url_returns_url_and_expiration(monkeypatch: pytest.MonkeyPatch) -> None:
    service = FileService()
    monkeypatch.setattr("app.services.file_service.get_storage_bucket", lambda: _FakeBucket(exists=True))

    data = service.generate_signed_download_url(
        file_path="library/guide.pdf",
        file_name="guide.pdf",
        expires_in_minutes=10,
    )

    assert data["download_url"] == "https://signed.example.com/file"
    expires_at = datetime.fromisoformat(data["expires_at"])
    assert expires_at.tzinfo == UTC


def test_generate_signed_download_url_raises_when_missing_path() -> None:
    service = FileService()

    with pytest.raises(AppException) as exc:
        service.generate_signed_download_url(file_path="", file_name="guide.pdf")

    assert exc.value.code == "INVALID_FILE_PATH"


def test_generate_signed_download_url_raises_when_file_not_found(monkeypatch: pytest.MonkeyPatch) -> None:
    service = FileService()
    monkeypatch.setattr("app.services.file_service.get_storage_bucket", lambda: _FakeBucket(exists=False))

    with pytest.raises(AppException) as exc:
        service.generate_signed_download_url(file_path="library/missing.pdf", file_name="missing.pdf")

    assert exc.value.code == "MATERIAL_NOT_FOUND"
