from collections.abc import Generator
from functools import lru_cache
from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.application.ports.auth_ports import (
    AuditLogPort,
    PasswordHasherPort,
    TokenServicePort,
    UserRepositoryPort,
)
from app.application.ports.plot_port import PlotParserFactoryPort, PlotRepositoryPort
from app.application.ports.property_port import PropertyRepositoryPort
from app.infrastructure.config.settings import Settings, get_settings
from app.infrastructure.database.plot_repository import PostgresPlotRepository
from app.infrastructure.database.property_repository import PostgresPropertyRepository
from app.infrastructure.database.user_repository import (
    PostgresAuditLogRepository,
    PostgresUserRepository,
)
from app.infrastructure.geo.plot_parsers import PlotParserFactory
from app.infrastructure.security.argon2_hasher import Argon2PasswordHasher
from app.infrastructure.security.jwt_service import JWTTokenService

bearer_scheme = HTTPBearer(auto_error=False)


@lru_cache
def _get_session_factory(database_url: str) -> sessionmaker[Session]:
    engine = create_engine(database_url, pool_pre_ping=True)
    return sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db_session(
    settings: Annotated[Settings, Depends(get_settings)],
) -> Generator[Session, None, None]:
    factory = _get_session_factory(settings.database_url)
    session = factory()
    try:
        yield session
    finally:
        session.close()


def get_user_repo(session: Annotated[Session, Depends(get_db_session)]) -> UserRepositoryPort:
    return PostgresUserRepository(session)


def get_audit_repo(session: Annotated[Session, Depends(get_db_session)]) -> AuditLogPort:
    return PostgresAuditLogRepository(session)


def get_property_repo(
    session: Annotated[Session, Depends(get_db_session)],
) -> PropertyRepositoryPort:
    return PostgresPropertyRepository(session)


def get_plot_repo(session: Annotated[Session, Depends(get_db_session)]) -> PlotRepositoryPort:
    return PostgresPlotRepository(session)


def get_plot_parser_factory() -> PlotParserFactoryPort:
    return PlotParserFactory()


def get_password_hasher() -> PasswordHasherPort:
    return Argon2PasswordHasher()


def get_token_service(
    settings: Annotated[Settings, Depends(get_settings)],
) -> TokenServicePort:
    return JWTTokenService(
        secret_key=settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
        expire_minutes=settings.jwt_expire_minutes,
    )


def get_current_user_id(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    token_service: Annotated[TokenServicePort, Depends(get_token_service)],
) -> UUID:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de autenticação não informado.",
        )
    user_id = token_service.decode_subject(credentials.credentials)
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido ou expirado.",
        )
    return user_id
