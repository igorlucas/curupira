from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID, uuid4


class DomainError(Exception):
    """Exceção base de regras de negócio do domínio."""


class ConsentRequiredError(DomainError):
    """Exige aceite explícito da política de privacidade (LGPD)."""


class EmailAlreadyRegisteredError(DomainError):
    """Impede cadastro duplicado para o mesmo e-mail."""


class InvalidCredentialsError(DomainError):
    """Credenciais inválidas no processo de autenticação."""


class UserNotFoundError(DomainError):
    """Usuário não encontrado para a operação solicitada."""


class InvalidUserNameError(DomainError):
    """Nome de usuário inválido (deve ter entre 2 e 150 caracteres)."""


def validate_user_name(name: str) -> str:
    """Normaliza e valida o nome do usuário no domínio."""
    clean_name = name.strip()
    if not (2 <= len(clean_name) <= 150):
        raise InvalidUserNameError("Nome deve ter entre 2 e 150 caracteres.")
    return clean_name


@dataclass(slots=True)
class User:
    """Entidade de usuário titular de dados na plataforma."""

    name: str
    email: str
    password_hash: str
    lgpd_consent_at: datetime | None
    role: str = "user"
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))


@dataclass(frozen=True, slots=True)
class AuditLogEntry:
    """Registro de trilha de auditoria para ações críticas e LGPD."""

    action: str
    resource_type: str
    user_id: UUID | None = None
    id: UUID = field(default_factory=uuid4)
    occurred_at: datetime = field(default_factory=lambda: datetime.now(UTC))


@dataclass(frozen=True, slots=True)
class AuthToken:
    """Token de acesso emitido após autenticação."""

    access_token: str
    token_type: str = "bearer"
