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


def test_admin_patch_and_delete_access_request() -> None:
    from datetime import UTC, datetime
    from uuid import uuid4

    from app.infrastructure.database.models import AccessRequestModel
    from app.presentation.api.v1.admin import require_admin

    req_id = uuid4()
    stored = AccessRequestModel(
        id=req_id,
        name="João",
        email="joao@fazenda.com",
        organization="Fazenda Antiga",
        phone="69999990000",
        interest="Monitoramento florestal",
        status="pending",
        lgpd_consent_at=datetime.now(UTC),
        created_at=datetime.now(UTC),
    )

    class _AdminDb:
        def __init__(self) -> None:
            self.deleted = False

        def get(self, _model: object, item_id: object) -> object | None:
            if not self.deleted and item_id == req_id:
                return stored
            return None

        def commit(self) -> None:
            pass

        def delete(self, _item: object) -> None:
            self.deleted = True

    app = create_app()
    fake_db = _AdminDb()
    app.dependency_overrides[get_db_session] = lambda: fake_db
    client = TestClient(app)

    # Sem autenticação/admin -> 401/403
    r_unauth = client.patch(f"/api/v1/admin/access-requests/{req_id}", json={"name": "X"})
    assert r_unauth.status_code in (401, 403)

    app.dependency_overrides[require_admin] = lambda: uuid4()

    # Null explícito em campo obrigatório -> 422
    r_null = client.patch(f"/api/v1/admin/access-requests/{req_id}", json={"name": None})
    assert r_null.status_code == 422

    # Atualização parcial e limpeza de campo opcional -> 200
    r_patch = client.patch(
        f"/api/v1/admin/access-requests/{req_id}",
        json={"name": "João Atualizado", "organization": ""},
    )
    assert r_patch.status_code == 200
    assert r_patch.json()["name"] == "João Atualizado"
    assert r_patch.json()["organization"] is None

    # Exclusão -> 204 e depois 404
    assert client.delete(f"/api/v1/admin/access-requests/{req_id}").status_code == 204
    assert client.delete(f"/api/v1/admin/access-requests/{req_id}").status_code == 404
