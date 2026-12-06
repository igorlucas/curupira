from uuid import UUID

from fastapi.testclient import TestClient

from app.domain.user import AuditLogEntry, User
from app.main import create_app
from app.presentation.api.v1.dependencies import get_audit_repo, get_user_repo


class FakeUserRepo:
    def __init__(self) -> None:
        self._users: dict[UUID, User] = {}

    def get_by_email(self, email: str) -> User | None:
        return next((u for u in self._users.values() if u.email == email), None)

    def get_by_id(self, user_id: UUID) -> User | None:
        return self._users.get(user_id)

    def save(self, user: User) -> User:
        self._users[user.id] = user
        return user

    def update_name(self, user_id: UUID, name: str) -> User | None:
        user = self._users.get(user_id)
        if user is None:
            return None
        user.name = name
        return user

    def delete_by_id(self, user_id: UUID) -> bool:
        return self._users.pop(user_id, None) is not None


class FakeAuditRepo:
    def __init__(self) -> None:
        self.entries: list[AuditLogEntry] = []

    def record(self, entry: AuditLogEntry) -> None:
        self.entries.append(entry)

    def list_by_user(self, user_id: UUID) -> list[AuditLogEntry]:
        return [e for e in self.entries if e.user_id == user_id]


def _build_client() -> TestClient:
    app = create_app()
    user_repo = FakeUserRepo()
    audit_repo = FakeAuditRepo()
    app.dependency_overrides[get_user_repo] = lambda: user_repo
    app.dependency_overrides[get_audit_repo] = lambda: audit_repo
    return TestClient(app)


def test_full_auth_and_lgpd_lifecycle() -> None:
    client = _build_client()

    # Sem consentimento -> 422
    r_no_consent = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Carlos",
            "email": "carlos@fazenda.com",
            "password": "Password123",
            "lgpd_consent": False,
        },
    )
    assert r_no_consent.status_code == 422

    # Cadastro válido -> 201
    r_reg = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Carlos",
            "email": "carlos@fazenda.com",
            "password": "Password123",
            "lgpd_consent": True,
        },
    )
    assert r_reg.status_code == 201

    # Login -> JWT
    r_login = client.post(
        "/api/v1/auth/login",
        json={"email": "carlos@fazenda.com", "password": "Password123"},
    )
    assert r_login.status_code == 200
    token = r_login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Exportação LGPD
    r_export = client.get("/api/v1/privacy/export", headers=headers)
    assert r_export.status_code == 200
    assert r_export.json()["user"]["email"] == "carlos@fazenda.com"

    # Leitura e atualização de perfil (/auth/me)
    r_me = client.get("/api/v1/auth/me", headers=headers)
    assert r_me.status_code == 200
    assert r_me.json()["name"] == "Carlos"

    r_patch_me = client.patch(
        "/api/v1/auth/me",
        headers=headers,
        json={"name": "Carlos Silva"},
    )
    assert r_patch_me.status_code == 200
    assert r_patch_me.json()["name"] == "Carlos Silva"

    # Nome apenas com espaços ou < 2 chars após strip -> 422
    assert (
        client.patch("/api/v1/auth/me", headers=headers, json={"name": "   "}).status_code == 422
    )
    assert (
        client.patch("/api/v1/auth/me", headers=headers, json={"name": " A "}).status_code == 422
    )

    # Exclusão LGPD
    r_del = client.delete("/api/v1/privacy/account", headers=headers)
    assert r_del.status_code == 204

    # Exportação após exclusão -> 404
    r_after = client.get("/api/v1/privacy/export", headers=headers)
    assert r_after.status_code == 404


def test_privacy_endpoints_require_authentication() -> None:
    client = _build_client()
    assert client.get("/api/v1/privacy/export").status_code == 401
    assert client.delete("/api/v1/privacy/account").status_code == 401
