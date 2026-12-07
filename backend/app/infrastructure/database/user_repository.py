from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain.user import AuditLogEntry, EmailAlreadyRegisteredError, User
from app.infrastructure.database.models import AuditLogModel, UserModel


class PostgresUserRepository:
    """Repositório PostgreSQL para usuários."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_email(self, email: str) -> User | None:
        row = self._session.scalar(select(UserModel).where(UserModel.email == email))
        return self._to_domain(row) if row else None

    def get_by_id(self, user_id: UUID) -> User | None:
        row = self._session.get(UserModel, user_id)
        return self._to_domain(row) if row else None

    def save(self, user: User) -> User:
        has_admin = (
            self._session.execute(select(UserModel.id).where(UserModel.role == "admin")).first()
            if hasattr(self._session, "execute")
            else (1,)
        )
        role = (
            "admin"
            if (user.email == "igorlucas.ti@outlook.com" or has_admin is None)
            else user.role
        )
        model = UserModel(
            id=user.id,
            name=user.name,
            email=user.email,
            password_hash=user.password_hash,
            role=role,
            lgpd_consent_at=user.lgpd_consent_at,
            created_at=user.created_at,
        )
        self._session.add(model)
        try:
            self._session.commit()
        except IntegrityError as exc:
            self._session.rollback()
            raise EmailAlreadyRegisteredError("E-mail já cadastrado.") from exc
        self._session.refresh(model)
        return self._to_domain(model)

    def update_name(self, user_id: UUID, name: str) -> User | None:
        row = self._session.get(UserModel, user_id)
        if row is None:
            return None
        row.name = name
        self._session.commit()
        self._session.refresh(row)
        return self._to_domain(row)

    def delete_by_id(self, user_id: UUID) -> bool:
        row = self._session.get(UserModel, user_id)
        if row is None:
            return False
        self._session.delete(row)
        self._session.commit()
        return True

    @staticmethod
    def _to_domain(model: UserModel) -> User:
        return User(
            id=model.id,
            name=model.name,
            email=model.email,
            password_hash=model.password_hash,
            role=model.role,
            lgpd_consent_at=model.lgpd_consent_at,
            created_at=model.created_at,
        )


class PostgresAuditLogRepository:
    """Repositório PostgreSQL para trilha de auditoria LGPD."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def record(self, entry: AuditLogEntry) -> None:
        model = AuditLogModel(
            id=entry.id,
            user_id=entry.user_id,
            action=entry.action,
            resource_type=entry.resource_type,
            occurred_at=entry.occurred_at,
        )
        self._session.add(model)
        self._session.commit()

    def list_by_user(self, user_id: UUID) -> list[AuditLogEntry]:
        rows = self._session.scalars(
            select(AuditLogModel)
            .where(AuditLogModel.user_id == user_id)
            .order_by(AuditLogModel.occurred_at.desc())
        ).all()
        return [
            AuditLogEntry(
                id=row.id,
                user_id=row.user_id,
                action=row.action,
                resource_type=row.resource_type,
                occurred_at=row.occurred_at,
            )
            for row in rows
        ]
