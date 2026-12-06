from uuid import UUID

import pytest

from app.application.use_cases.auth_lgpd import (
    DeleteUserAccountUseCase,
    ExportUserDataUseCase,
    LoginUserUseCase,
    RegisterUserUseCase,
)
from app.domain.user import (
    AuditLogEntry,
    ConsentRequiredError,
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
    User,
)
from app.infrastructure.security.argon2_hasher import Argon2PasswordHasher
from app.infrastructure.security.jwt_service import JWTTokenService


class InMemoryUserRepo:
    def __init__(self) -> None:
        self._users: dict[UUID, User] = {}

    def get_by_email(self, email: str) -> User | None:
        return next((u for u in self._users.values() if u.email == email), None)

    def get_by_id(self, user_id: UUID) -> User | None:
        return self._users.get(user_id)

    def save(self, user: User) -> User:
        self._users[user.id] = user
        return user

    def delete_by_id(self, user_id: UUID) -> bool:
        return self._users.pop(user_id, None) is not None


class InMemoryAuditRepo:
    def __init__(self) -> None:
        self.entries: list[AuditLogEntry] = []

    def record(self, entry: AuditLogEntry) -> None:
        self.entries.append(entry)

    def list_by_user(self, user_id: UUID) -> list[AuditLogEntry]:
        return [e for e in self.entries if e.user_id == user_id]


def test_register_requires_lgpd_consent() -> None:
    use_case = RegisterUserUseCase(
        user_repo=InMemoryUserRepo(),
        audit_repo=InMemoryAuditRepo(),
        password_hasher=Argon2PasswordHasher(),
    )

    with pytest.raises(ConsentRequiredError):
        use_case.execute("Maria", "maria@fazenda.com", "SenhaForte123", lgpd_consent=False)


def test_register_prevents_duplicate_email() -> None:
    user_repo = InMemoryUserRepo()
    audit_repo = InMemoryAuditRepo()
    use_case = RegisterUserUseCase(user_repo, audit_repo, Argon2PasswordHasher())
    use_case.execute("Maria", "Maria@Fazenda.com", "SenhaForte123", lgpd_consent=True)

    with pytest.raises(EmailAlreadyRegisteredError):
        use_case.execute("Maria 2", "maria@fazenda.com", "OutraSenha123", lgpd_consent=True)


def test_login_issues_valid_jwt_and_rejects_wrong_password() -> None:
    user_repo = InMemoryUserRepo()
    audit_repo = InMemoryAuditRepo()
    hasher = Argon2PasswordHasher()
    token_svc = JWTTokenService(secret_key="test-secret", expire_minutes=30)

    user = RegisterUserUseCase(user_repo, audit_repo, hasher).execute(
        "João", "joao@fazenda.com", "SenhaForte123", lgpd_consent=True
    )
    login_uc = LoginUserUseCase(user_repo, audit_repo, hasher, token_svc)

    token = login_uc.execute("joao@fazenda.com", "SenhaForte123")
    assert token_svc.decode_subject(token.access_token) == user.id

    with pytest.raises(InvalidCredentialsError):
        login_uc.execute("joao@fazenda.com", "SenhaErrada")


def test_export_and_delete_user_data_lgpd() -> None:
    user_repo = InMemoryUserRepo()
    audit_repo = InMemoryAuditRepo()
    user = RegisterUserUseCase(user_repo, audit_repo, Argon2PasswordHasher()).execute(
        "Ana", "ana@fazenda.com", "SenhaForte123", lgpd_consent=True
    )

    exported = ExportUserDataUseCase(user_repo, audit_repo).execute(user.id)
    assert exported["user"]["email"] == "ana@fazenda.com"
    assert len(exported["audit_logs"]) >= 2

    DeleteUserAccountUseCase(user_repo, audit_repo).execute(user.id)
    assert user_repo.get_by_id(user.id) is None
    assert any(e.action == "ACCOUNT_DELETED" for e in audit_repo.entries)
