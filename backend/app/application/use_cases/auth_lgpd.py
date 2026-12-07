from datetime import UTC, datetime
from uuid import UUID

from app.application.ports.auth_ports import (
    AuditLogPort,
    PasswordHasherPort,
    TokenServicePort,
    UserRepositoryPort,
)
from app.domain.user import (
    AuditLogEntry,
    AuthToken,
    ConsentRequiredError,
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
    User,
    UserNotFoundError,
    validate_user_name,
)


class RegisterUserUseCase:
    """Caso de uso para cadastro de usuário com consentimento obrigatório LGPD."""

    def __init__(
        self,
        user_repo: UserRepositoryPort,
        audit_repo: AuditLogPort,
        password_hasher: PasswordHasherPort,
    ) -> None:
        self._user_repo = user_repo
        self._audit_repo = audit_repo
        self._password_hasher = password_hasher

    def execute(self, name: str, email: str, password: str, lgpd_consent: bool) -> User:
        if not lgpd_consent:
            raise ConsentRequiredError("Aceite da política de privacidade (LGPD) é obrigatório.")

        normalized_email = email.strip().lower()
        if self._user_repo.get_by_email(normalized_email) is not None:
            raise EmailAlreadyRegisteredError("E-mail já cadastrado.")

        user = User(
            name=name.strip(),
            email=normalized_email,
            password_hash=self._password_hasher.hash(password),
            lgpd_consent_at=datetime.now(UTC),
        )
        saved = self._user_repo.save(user)
        self._audit_repo.record(
            AuditLogEntry(user_id=saved.id, action="USER_REGISTERED", resource_type="USER")
        )
        return saved


class LoginUserUseCase:
    """Caso de uso para autenticação via e-mail e senha emitindo JWT."""

    # Hash Argon2id dummy para mitigar enumeração de contas por timing attack
    _DUMMY_PASSWORD_HASH = (
        "$argon2id$v=19$m=65536,t=3,p=4$c29tZXNhbHQ$RdescudvJCsgt3ub+b+dWRWJTmaaJObG"
    )

    def __init__(
        self,
        user_repo: UserRepositoryPort,
        audit_repo: AuditLogPort,
        password_hasher: PasswordHasherPort,
        token_service: TokenServicePort,
    ) -> None:
        self._user_repo = user_repo
        self._audit_repo = audit_repo
        self._password_hasher = password_hasher
        self._token_service = token_service

    def execute(self, email: str, password: str) -> AuthToken:
        normalized_email = email.strip().lower()
        user = self._user_repo.get_by_email(normalized_email)
        if user is None:
            self._password_hasher.verify(password, self._DUMMY_PASSWORD_HASH)
            raise InvalidCredentialsError("E-mail ou senha inválidos.")
        if not self._password_hasher.verify(password, user.password_hash):
            raise InvalidCredentialsError("E-mail ou senha inválidos.")

        token = self._token_service.create_access_token(user.id)
        self._audit_repo.record(
            AuditLogEntry(user_id=user.id, action="USER_LOGIN", resource_type="USER")
        )
        return AuthToken(access_token=token)


class ExportUserDataUseCase:
    """Caso de uso LGPD para exportação dos dados do titular."""

    def __init__(self, user_repo: UserRepositoryPort, audit_repo: AuditLogPort) -> None:
        self._user_repo = user_repo
        self._audit_repo = audit_repo

    def execute(self, user_id: UUID) -> dict:
        user = self._user_repo.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError("Usuário não encontrado.")

        self._audit_repo.record(
            AuditLogEntry(user_id=user.id, action="DATA_EXPORTED", resource_type="USER")
        )
        logs = self._audit_repo.list_by_user(user.id)
        return {
            "user": {
                "id": str(user.id),
                "name": user.name,
                "email": user.email,
                "lgpd_consent_at": user.lgpd_consent_at.isoformat()
                if user.lgpd_consent_at
                else None,
                "created_at": user.created_at.isoformat(),
            },
            "audit_logs": [
                {
                    "action": entry.action,
                    "resource_type": entry.resource_type,
                    "occurred_at": entry.occurred_at.isoformat(),
                }
                for entry in logs
            ],
        }


class DeleteUserAccountUseCase:
    """Caso de uso LGPD para exclusão dos dados do titular."""

    def __init__(self, user_repo: UserRepositoryPort, audit_repo: AuditLogPort) -> None:
        self._user_repo = user_repo
        self._audit_repo = audit_repo

    def execute(self, user_id: UUID) -> None:
        user = self._user_repo.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError("Usuário não encontrado.")

        self._audit_repo.record(
            AuditLogEntry(user_id=None, action="ACCOUNT_DELETED", resource_type="USER")
        )
        self._user_repo.delete_by_id(user_id)


class GetProfileUseCase:
    """Caso de uso para leitura do perfil do usuário autenticado."""

    def __init__(self, user_repo: UserRepositoryPort) -> None:
        self._user_repo = user_repo

    def execute(self, user_id: UUID) -> User:
        user = self._user_repo.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError("Usuário não encontrado.")
        return user


class UpdateProfileUseCase:
    """Caso de uso para atualização do nome do usuário autenticado."""

    def __init__(self, user_repo: UserRepositoryPort, audit_repo: AuditLogPort) -> None:
        self._user_repo = user_repo
        self._audit_repo = audit_repo

    def execute(self, user_id: UUID, name: str) -> User:
        clean_name = validate_user_name(name)
        updated = self._user_repo.update_name(user_id=user_id, name=clean_name)
        if updated is None:
            raise UserNotFoundError("Usuário não encontrado.")
        self._audit_repo.record(
            AuditLogEntry(user_id=user_id, action="PROFILE_UPDATED", resource_type="USER")
        )
        return updated
