from fastapi.testclient import TestClient

from app.main import create_app
from app.presentation.api.v1.dependencies import get_db_session


class _FakeSession:
    def __init__(self) -> None:
        self.items: list[object] = []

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
