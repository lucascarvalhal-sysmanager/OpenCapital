from __future__ import annotations

from datetime import UTC, datetime

import pytest

from app.services.education_service import EducationService


class _FakeSnapshot:
    def __init__(self, payload: dict, exists: bool = True) -> None:
        self._payload = payload
        self.exists = exists

    def to_dict(self) -> dict:
        return dict(self._payload)


class _FakeDocRef:
    def __init__(self, payload: dict | None) -> None:
        self._payload = payload

    def get(self) -> _FakeSnapshot:
        if self._payload is None:
            return _FakeSnapshot({}, exists=False)
        return _FakeSnapshot(self._payload, exists=True)


class _FakeQuery:
    def __init__(self, docs: list[dict]) -> None:
        self._docs = docs

    def stream(self):
        return [_FakeSnapshot(payload) for payload in self._docs]


class _FakeCollection:
    def __init__(self, docs: list[dict], user_map: dict[str, dict] | None = None) -> None:
        self._docs = docs
        self._user_map = user_map or {}

    def stream(self):
        return [_FakeSnapshot(payload) for payload in self._docs]

    def document(self, uid: str) -> _FakeDocRef:
        return _FakeDocRef(self._user_map.get(uid))


class _FakeDB:
    def __init__(self, *, classes: list[dict], users: dict[str, dict]) -> None:
        self._classes = classes
        self._users = users

    def collection(self, name: str):
        if name == "education_live_classes":
            return _FakeCollection(self._classes)
        if name == "users":
            return _FakeCollection([], user_map=self._users)
        return _FakeCollection([])


def test_list_live_classes_filters_by_level_and_orders(monkeypatch: pytest.MonkeyPatch) -> None:
    now = datetime(2026, 3, 9, 12, 0, tzinfo=UTC)
    monkeypatch.setattr(EducationService, "_now", staticmethod(lambda: now))

    classes = [
        {
            "id": "c1",
            "title": "Aula Intermediaria",
            "professor": "Ana",
            "category": "price-action",
            "zoom_link": "https://zoom.us/j/1",
            "scheduled_at": "2026-03-11T12:00:00+00:00",
            "duration_minutes": 60,
            "trader_level": "intermediario",
        },
        {
            "id": "c2",
            "title": "Aula Avancada",
            "professor": "Beto",
            "category": "fluxo",
            "zoom_link": "https://zoom.us/j/2",
            "scheduled_at": "2026-03-10T12:00:00+00:00",
            "duration_minutes": 60,
            "trader_level": "avancado",
        },
        {
            "id": "c3",
            "title": "Aula Iniciante",
            "professor": "Caio",
            "category": "bases",
            "zoom_link": "https://zoom.us/j/3",
            "scheduled_at": "2026-03-10T10:00:00+00:00",
            "duration_minutes": 45,
            "trader_level": "iniciante",
        },
    ]

    db = _FakeDB(classes=classes, users={"uid-trader": {"trader_level": "intermediario"}})
    service = EducationService(db_client=db)

    data = service.list_live_classes(uid="uid-trader")

    assert data["week_start"] == "2026-03-09"
    assert data["week_end"] == "2026-03-15"
    assert [item["id"] for item in data["classes"]] == ["c3", "c1"]
    assert all(item["trader_level"] != "avancado" for item in data["classes"])


def test_list_live_classes_marks_past_and_live_now(monkeypatch: pytest.MonkeyPatch) -> None:
    now = datetime(2026, 3, 9, 12, 0, tzinfo=UTC)
    monkeypatch.setattr(EducationService, "_now", staticmethod(lambda: now))

    classes = [
        {
            "id": "past",
            "title": "Aula passada",
            "professor": "Ana",
            "category": "bases",
            "zoom_link": "https://zoom.us/j/past",
            "scheduled_at": "2026-03-09T09:00:00+00:00",
            "duration_minutes": 60,
            "trader_level": "iniciante",
        },
        {
            "id": "live",
            "title": "Aula ao vivo",
            "professor": "Beto",
            "category": "bases",
            "zoom_link": "https://zoom.us/j/live",
            "scheduled_at": "2026-03-09T11:30:00+00:00",
            "duration_minutes": 90,
            "trader_level": "iniciante",
        },
    ]

    db = _FakeDB(classes=classes, users={"uid-trader": {"trader_level": "iniciante"}})
    service = EducationService(db_client=db)

    data = service.list_live_classes(uid="uid-trader")
    by_id = {item["id"]: item for item in data["classes"]}

    assert by_id["past"]["is_past"] is True
    assert by_id["past"]["is_live_now"] is False
    assert by_id["live"]["is_past"] is False
    assert by_id["live"]["is_live_now"] is True
