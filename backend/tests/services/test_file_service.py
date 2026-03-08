from __future__ import annotations

from datetime import UTC, datetime

import pytest

from app.core.exceptions import AppException
from app.services.file_service import FileService


class _FakeBlob:
    def __init__(self, *, exists: bool = True) -> None:
        self._exists = exists
        self.deleted = False
        self.uploaded_data: bytes | None = None
        self.uploaded_content_type: str | None = None

    def exists(self) -> bool:
        return self._exists

    def upload_from_string(self, file_bytes: bytes, content_type: str = "application/octet-stream") -> None:
        self.uploaded_data = file_bytes
        self.uploaded_content_type = content_type

    def delete(self) -> None:
        self.deleted = True

    def generate_signed_url(self, *, version: str, expiration, method: str, response_disposition: str):
        assert version == "v4"
        assert method == "GET"
        assert "attachment" in response_disposition
        return "https://signed.example.com/file"


class _FakeBucket:
    def __init__(self, *, exists: bool = True) -> None:
        self._exists = exists
        self.name = "fake-bucket"
        self.blobs: dict[str, _FakeBlob] = {}

    def blob(self, _path: str) -> _FakeBlob:
        if _path not in self.blobs:
            self.blobs[_path] = _FakeBlob(exists=self._exists)
        return self.blobs[_path]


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


def test_upload_material_file_returns_metadata(monkeypatch: pytest.MonkeyPatch) -> None:
    service = FileService()
    bucket = _FakeBucket(exists=True)
    monkeypatch.setattr("app.services.file_service.get_storage_bucket", lambda: bucket)

    data = service.upload_material_file(
        file_bytes=b"abc",
        file_name="material.pdf",
        content_type="application/pdf",
    )

    assert data["file_type"] == "pdf"
    assert data["file_size"] == 3
    assert str(data["storage_path"]).startswith("education/materials/")
    assert str(data["file_url"]).startswith("gs://fake-bucket/")


def test_upload_material_file_raises_for_invalid_file_type() -> None:
    service = FileService()

    with pytest.raises(AppException) as exc:
        service.upload_material_file(
            file_bytes=b"abc",
            file_name="material.exe",
            content_type="application/octet-stream",
        )

    assert exc.value.code == "INVALID_FILE_TYPE"


def test_delete_file_calls_storage_delete(monkeypatch: pytest.MonkeyPatch) -> None:
    service = FileService()
    bucket = _FakeBucket(exists=True)
    blob = bucket.blob("education/materials/material.pdf")
    monkeypatch.setattr("app.services.file_service.get_storage_bucket", lambda: bucket)

    service.delete_file(file_path="education/materials/material.pdf")

    assert blob.deleted is True
