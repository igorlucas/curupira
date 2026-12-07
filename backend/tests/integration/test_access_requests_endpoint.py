from fastapi.testclient import TestClient

from app.main import create_app
from app.presentation.api.v1.dependencies import get_db_session


class _FakeScalars:
    def __init__(self, item: object | None) -> None:
        self._item = item

    def first(self) -> object | None:
        return self._item


class _FakeResult:
    def __init__(self, item: object | None) -> None:
        self._item = item

    def scalars(self) -> _FakeScalars:
        return _FakeScalars(self._item)


class _FakeSession:
    def __init__(self) -> None:
        self.items: list[object] = []

    def execute(self, stmt: object) -> _FakeScalars:
        # Retorna item apenas quando a consulta é sobre AccessRequestModel (e não UserModel)
        if "users" in str(stmt):
            return _FakeResult(None)
        return _FakeResult(self.items[0] if self.items else None)

    def add(self, item: object) -> None:
        self.items.append(item)

    def commit(self) -> None:
        pass


def _build_client() -> tuple[TestClient, _FakeSession]:
    app = create_app()
    fake_db = _FakeSession()
    app.dependency_overrides[get_db_session] = lambda: fake_db
    return TestClient(app), fake_db


def test_create_access_request_persists_and_rejects_whitespace() -> None:
    client, fake_db = _build_client()

    r_bad = client.post(
        "/api/v1/access-requests",
        json={
            "name": "   ",
            "email": "novo@fazenda.com",
            "organization": "   ",
            "interest": "     ",
        },
    )
    assert r_bad.status_code == 422

    r_ok = client.post(
        "/api/v1/access-requests",
        json={
            "name": "  Maria Silva  ",
            "email": "Maria@Fazenda.com",
            "organization": "   ",
            "phone": "  (69) 99999-9999  ",
            "interest": "  Monitoramento de 500 ha de eucalipto  ",
            "lgpd_consent": True,
        },
    )
    assert r_ok.status_code == 201
    body = r_ok.json()
    assert body["name"] == "Maria Silva"
    assert body["email"] == "maria@fazenda.com"
    assert body["organization"] is None
    assert body["phone"] == "(69) 99999-9999"
    assert body["status"] == "pending"
    assert len(fake_db.items) == 1

    r_dup = client.post(
        "/api/v1/access-requests",
        json={
            "name": "Maria Silva",
            "email": "maria@fazenda.com",
            "interest": "Nova tentativa com mesmo email",
            "lgpd_consent": True,
        },
    )
    assert r_dup.status_code == 409
