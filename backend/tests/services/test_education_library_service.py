from __future__ import annotations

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
    def __init__(self, *, materials: list[tuple[str, dict]], users: dict[str, dict]) -> None:
        self._materials = materials
        self._users = users

    def collection(self, name: str):
        if name == "education_materials":
            return _FakeCollection(self._materials)
        if name == "users":
            return _FakeCollection([], user_map=self._users)
        return _FakeCollection([])


def test_list_library_materials_filters_by_level_and_maps_fields() -> None:
    materials = [
        (
            "m3",
            {
                "title": "Planilha Avancada",
                "description": "Conteudo avancado",
                "category": "planilhas",
                "file_type": "xlsx",
                "file_size": 1500,
                "file_path": "library/advanced.xlsx",
                "trader_level": "avancado",
                "is_active": True,
            },
        ),
        (
            "m2",
            {
                "title": "Guia de Risco",
                "description": "PDF basico",
                "category": "pdf",
                "file_type": "pdf",
                "file_size": 800,
                "file_path": "library/risk.pdf",
                "trader_level": "iniciante",
                "is_active": True,
            },
        ),
        (
            "m1",
            {
                "title": "Workbook Intermediario",
                "description": "Planilha intermediaria",
                "category": "planilhas",
                "file_type": "xlsx",
                "file_size": 1200,
                "file_path": "library/intermediate.xlsx",
                "trader_level": "intermediario",
                "is_active": True,
            },
        ),
    ]

    db = _FakeDB(materials=materials, users={"uid-trader": {"trader_level": "intermediario"}})
    service = EducationService(db_client=db)

    data = service.list_library_materials(uid="uid-trader")

    assert [item["id"] for item in data["materials"]] == ["m2", "m1"]
    assert all(item["trader_level"] != "avancado" for item in data["materials"])
    by_id = {item["id"]: item for item in data["materials"]}
    assert by_id["m1"]["file_path"] == "library/intermediate.xlsx"


def test_list_library_materials_applies_fallbacks_for_missing_metadata() -> None:
    materials = [
        (
            "m1",
            {
                "title": "",
                "description": None,
                "category": None,
                "file_type": None,
                "file_size": "not-a-number",
                "file_path": "",
                "trader_level": "iniciante",
                "is_active": True,
            },
        )
    ]

    db = _FakeDB(materials=materials, users={"uid-trader": {"trader_level": "iniciante"}})
    service = EducationService(db_client=db)

    data = service.list_library_materials(uid="uid-trader")
    item = data["materials"][0]

    assert item["title"] == "Material sem titulo"
    assert item["description"] == ""
    assert item["category"] == "geral"
    assert item["file_type"] == "unknown"
    assert item["file_size"] == 0
    assert item["is_available"] is False


def test_get_library_material_by_id_returns_item_or_none() -> None:
    materials = [
        (
            "m1",
            {
                "title": "Guia",
                "description": "Descricao",
                "category": "pdf",
                "file_type": "pdf",
                "file_size": 1024,
                "file_path": "library/guide.pdf",
                "trader_level": "iniciante",
                "is_active": True,
            },
        )
    ]

    db = _FakeDB(materials=materials, users={"uid-trader": {"trader_level": "iniciante"}})
    service = EducationService(db_client=db)

    found = service.get_library_material_by_id(uid="uid-trader", material_id="m1")
    missing = service.get_library_material_by_id(uid="uid-trader", material_id="missing")

    assert found is not None
    assert found["id"] == "m1"
    assert missing is None
