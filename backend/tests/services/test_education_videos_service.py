from __future__ import annotations

import pytest

from app.services.education_service import EducationService


class _FakeSnapshot:
    def __init__(self, payload: dict, doc_id: str = "", exists: bool = True) -> None:
        self._payload = payload
        self.id = doc_id
        self.exists = exists

    def to_dict(self) -> dict:
        return dict(self._payload)


class _FakeDocRef:
    def __init__(self, payload: dict | None) -> None:
        self._payload = payload

    def get(self) -> _FakeSnapshot:
        if self._payload is None:
            return _FakeSnapshot({}, "", exists=False)
        return _FakeSnapshot(self._payload, "", exists=True)


class _FakeCollection:
    def __init__(self, docs: list[tuple[str, dict]], user_map: dict[str, dict] | None = None) -> None:
        self._docs = docs
        self._user_map = user_map or {}

    def stream(self):
        return [_FakeSnapshot(payload, doc_id) for doc_id, payload in self._docs]

    def document(self, uid: str) -> _FakeDocRef:
        return _FakeDocRef(self._user_map.get(uid))


class _FakeDB:
    def __init__(self, *, videos: list[tuple[str, dict]], users: dict[str, dict]) -> None:
        self._videos = videos
        self._users = users

    def collection(self, name: str):
        if name == "education_videos":
            return _FakeCollection(self._videos)
        if name == "users":
            return _FakeCollection([], user_map=self._users)
        return _FakeCollection([])


def test_list_recorded_videos_filters_by_level_and_sorts(monkeypatch: pytest.MonkeyPatch) -> None:
    videos = [
        (
            "v3",
            {
                "title": "Fluxo Avancado",
                "description": "Aula avancada",
                "category": "Fluxo",
                "subject": "Tape Reading",
                "thumbnail_url": "https://img/v3.jpg",
                "panda_video_id": "panda-v3",
                "trader_level": "avancado",
                "is_active": True,
            },
        ),
        (
            "v2",
            {
                "title": "Introducao ao Swing",
                "description": "Aula basica",
                "category": "Basico",
                "subject": "Swing Trade",
                "thumbnail_url": "https://img/v2.jpg",
                "panda_video_id": "panda-v2",
                "trader_level": "iniciante",
                "is_active": True,
            },
        ),
        (
            "v1",
            {
                "title": "Gestao de Risco",
                "description": "Aula intermediaria",
                "category": "Basico",
                "subject": "Risco",
                "thumbnail_url": "https://img/v1.jpg",
                "panda_video_id": "panda-v1",
                "trader_level": "intermediario",
                "is_active": True,
            },
        ),
    ]

    db = _FakeDB(videos=videos, users={"uid-trader": {"trader_level": "intermediario"}})
    service = EducationService(db_client=db)
    monkeypatch.setattr(
        service,
        "_fetch_panda_videos_index",
        lambda: {
            "panda-v1": {"is_available": True, "embed_url": "", "duration_seconds": 0},
            "panda-v2": {"is_available": True, "embed_url": "", "duration_seconds": 0},
            "panda-v3": {"is_available": True, "embed_url": "", "duration_seconds": 0},
        },
    )

    data = service.list_recorded_videos(uid="uid-trader")

    assert data["source_status"] in {"ok", "partial", "unavailable"}
    assert [item["id"] for item in data["videos"]] == ["v1", "v2"]
    assert all(item["trader_level"] != "avancado" for item in data["videos"])


def test_list_recorded_videos_returns_unavailable_when_panda_client_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    videos = [
        (
            "v1",
            {
                "title": "Gestao de Risco",
                "description": "Aula intermediaria",
                "category": "Basico",
                "subject": "Risco",
                "thumbnail_url": "https://img/v1.jpg",
                "panda_video_id": "panda-v1",
                "trader_level": "iniciante",
                "is_active": True,
            },
        )
    ]

    db = _FakeDB(videos=videos, users={"uid-trader": {"trader_level": "iniciante"}})
    service = EducationService(db_client=db)

    monkeypatch.setattr(
        service,
        "_fetch_panda_videos_index",
        lambda: (_ for _ in ()).throw(RuntimeError("panda-down")),
    )

    data = service.list_recorded_videos(uid="uid-trader")

    assert data["source_status"] == "unavailable"
    assert data["videos"] == []
