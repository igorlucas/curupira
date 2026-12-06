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

    def update_name(self, user_id: UUID, name: str) -> User | None:
        user = self._users.get(user_id)
        if user is None:
            return None
        user.name = name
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


def test_settings_rejects_default_or_short_jwt_secret_in_production() -> None:
    from pydantic import ValidationError

    from app.infrastructure.config.settings import Settings

    with pytest.raises(ValidationError):
        Settings(app_env="production", jwt_secret_key="change-me-in-production-dev-only")

    with pytest.raises(ValidationError):
        Settings(
            app_env="production",
            jwt_secret_key="dev-only-secret-key-with-at-least-32-chars",
        )

    with pytest.raises(ValidationError):
        Settings(app_env="production", jwt_secret_key="short-secret")

    prod_settings = Settings(
        app_env="production",
        jwt_secret_key="a-very-strong-production-secret-key-with-32-plus-chars",
    )
    assert prod_settings.app_env == "production"


def test_login_runs_dummy_verify_for_unknown_email() -> None:
    class SpyHasher(Argon2PasswordHasher):
        def __init__(self) -> None:
            super().__init__()
            self.verify_calls = 0

        def verify(self, plain_password: str, password_hash: str) -> bool:
            self.verify_calls += 1
            return super().verify(plain_password, password_hash)

    spy_hasher = SpyHasher()
    login_uc = LoginUserUseCase(
        user_repo=InMemoryUserRepo(),
        audit_repo=InMemoryAuditRepo(),
        password_hasher=spy_hasher,
        token_service=JWTTokenService(secret_key="test-secret-key-with-at-least-32-chars"),
    )

    with pytest.raises(InvalidCredentialsError):
        login_uc.execute("naoexiste@fazenda.com", "QualquerSenha123")

    assert spy_hasher.verify_calls == 1


def test_postgres_user_repository_translates_integrity_error() -> None:
    from datetime import UTC, datetime

    from sqlalchemy.exc import IntegrityError

    from app.infrastructure.database.user_repository import PostgresUserRepository

    class FakeSession:
        def __init__(self) -> None:
            self.rolled_back = False

        def add(self, _obj: object) -> None:
            pass

        def commit(self) -> None:
            raise IntegrityError("INSERT", {}, Exception("duplicate key"))

        def rollback(self) -> None:
            self.rolled_back = True

    session = FakeSession()
    repo = PostgresUserRepository(session=session)  # type: ignore[arg-type]
    user = User(
        name="Teste",
        email="dup@fazenda.com",
        password_hash="hash",
        lgpd_consent_at=datetime.now(UTC),
    )

    with pytest.raises(EmailAlreadyRegisteredError):
        repo.save(user)

    assert session.rolled_back is True


def test_update_profile_validates_name_in_domain() -> None:
    from app.application.use_cases.auth_lgpd import UpdateProfileUseCase
    from app.domain.user import InvalidUserNameError

    user_repo = InMemoryUserRepo()
    audit_repo = InMemoryAuditRepo()
    user = RegisterUserUseCase(user_repo, audit_repo, Argon2PasswordHasher()).execute(
        "Ana", "ana@fazenda.com", "SenhaForte123", lgpd_consent=True
    )
    uc = UpdateProfileUseCase(user_repo, audit_repo)

    with pytest.raises(InvalidUserNameError):
        uc.execute(user.id, "   ")
    with pytest.raises(InvalidUserNameError):
        uc.execute(user.id, "A" * 151)
