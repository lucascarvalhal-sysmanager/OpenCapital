from __future__ import annotations

import pytest

from app.core.exceptions import AppException
from app.services.education_service import EducationService


class _FakeSnapshot:
    def __init__(self, payload: dict | None, doc_id: str) -> None:
        self._payload = payload
        self.id = doc_id
        self.exists = payload is not None

    def to_dict(self) -> dict:
        return dict(self._payload or {})


class _FakeDocRef:
    def __init__(self, collection: "_FakeCollection", doc_id: str) -> None:
        self._collection = collection
        self.id = doc_id

    def set(self, data: dict) -> None:
        self._collection._docs[self.id] = dict(data)

    def update(self, data: dict) -> None:
        current = self._collection._docs.get(self.id, {})
        current.update(data)
        self._collection._docs[self.id] = current

    def delete(self) -> None:
        self._collection._docs.pop(self.id, None)

    def get(self) -> _FakeSnapshot:
        return _FakeSnapshot(self._collection._docs.get(self.id), self.id)


class _FakeCollection:
    def __init__(self, docs: dict[str, dict] | None = None) -> None:
        self._docs = docs or {}
        self._counter = 0

    def stream(self):
        return [_FakeSnapshot(payload, doc_id) for doc_id, payload in self._docs.items()]

    def document(self, doc_id: str | None = None) -> _FakeDocRef:
        if doc_id is None:
            self._counter += 1
            doc_id = f"doc-{self._counter}"
        return _FakeDocRef(self, doc_id)


class _FakeDB:
    def __init__(self) -> None:
        self._collections: dict[str, _FakeCollection] = {}

    def collection(self, name: str) -> _FakeCollection:
        if name not in self._collections:
            self._collections[name] = _FakeCollection()
        return self._collections[name]


def test_create_admin_live_class_persists_document() -> None:
    db = _FakeDB()
    service = EducationService(db_client=db)

    created = service.create_admin_live_class(
        payload={
            "title": "Aula Abertura",
            "professor": "Ana",
            "category": "trading",
            "zoom_link": "https://zoom.us/j/123",
            "scheduled_at": "2026-03-10T19:00:00+00:00",
            "duration_minutes": 60,
            "trader_level": "iniciante",
            "is_active": True,
        },
        user_uid="admin-1",
    )

    assert created["id"] == "doc-1"
    assert created["created_by"] == "admin-1"
    assert created["trader_level"] == "iniciante"

    data = service.list_admin_live_classes()
    assert len(data["classes"]) == 1
    assert data["classes"][0]["title"] == "Aula Abertura"


def test_create_admin_video_requires_panda_video_match(monkeypatch: pytest.MonkeyPatch) -> None:
    db = _FakeDB()
    service = EducationService(db_client=db)
    monkeypatch.setattr(service, "_fetch_panda_videos_index", lambda: {"pv-ok": {"embed_url": "", "duration_seconds": 0}})

    with pytest.raises(AppException) as exc:
        service.create_admin_video(
            payload={
                "title": "Video",
                "description": "Desc",
                "category": "bases",
                "subject": "intro",
                "panda_video_id": "pv-missing",
                "trader_level": "iniciante",
            },
            user_uid="admin-1",
        )

    assert exc.value.code == "PANDA_VIDEO_NOT_FOUND"


def test_update_and_delete_admin_material() -> None:
    db = _FakeDB()
    service = EducationService(db_client=db)

    created = service.create_admin_material(
        payload={
            "title": "Guia",
            "description": "Material base",
            "category": "pdf",
            "trader_level": "iniciante",
            "is_active": True,
        },
        upload_data={
            "storage_path": "education/materials/abc.pdf",
            "file_url": "gs://bucket/education/materials/abc.pdf",
            "file_type": "pdf",
            "file_size": 1200,
        },
        user_uid="admin-1",
    )

    updated = service.update_admin_material(
        material_id=created["id"],
        payload={
            "title": "Guia Atualizado",
            "description": "Material base atualizado",
            "category": "pdf",
            "trader_level": "intermediario",
            "is_active": True,
        },
        upload_data=None,
        user_uid="admin-2",
    )

    assert updated["title"] == "Guia Atualizado"
    assert updated["trader_level"] == "intermediario"
    assert updated["updated_by"] == "admin-2"

    deleted_data = service.delete_admin_material(material_id=created["id"])
    assert deleted_data["id"] == created["id"]

    with pytest.raises(AppException) as exc:
        service.update_admin_material(
            material_id=created["id"],
            payload={
                "title": "X",
                "description": "Y",
                "category": "Z",
                "trader_level": "iniciante",
                "is_active": True,
            },
            upload_data=None,
            user_uid="admin-3",
        )

    assert exc.value.code == "MATERIAL_NOT_FOUND"
