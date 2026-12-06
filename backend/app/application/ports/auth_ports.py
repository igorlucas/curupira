from typing import Protocol
from uuid import UUID

from app.domain.user import AuditLogEntry, User


class UserRepositoryPort(Protocol):
    """Porta de persistência para usuários."""

    def get_by_email(self, email: str) -> User | None: ...

    def get_by_id(self, user_id: UUID) -> User | None: ...

    def save(self, user: User) -> User: ...

    def update_name(self, user_id: UUID, name: str) -> User | None: ...

    def delete_by_id(self, user_id: UUID) -> bool: ...


class AuditLogPort(Protocol):
    """Porta de registro de auditoria LGPD."""

    def record(self, entry: AuditLogEntry) -> None: ...

    def list_by_user(self, user_id: UUID) -> list[AuditLogEntry]: ...


class PasswordHasherPort(Protocol):
    """Porta de abstração para hash seguro de senhas."""

    def hash(self, plain_password: str) -> str: ...

    def verify(self, plain_password: str, password_hash: str) -> bool: ...


class TokenServicePort(Protocol):
    """Porta de emissão e validação de tokens JWT."""

    def create_access_token(self, user_id: UUID) -> str: ...

    def decode_subject(self, token: str) -> UUID | None: ...
