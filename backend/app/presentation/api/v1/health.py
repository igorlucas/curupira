from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.application.use_cases.check_health import CheckHealthUseCase
from app.domain.health import HealthState
from app.infrastructure.config.settings import Settings, get_settings
from app.infrastructure.database.health_adapter import PostgresHealthAdapter

router = APIRouter(tags=["Health"])


class DatabaseHealthResponse(BaseModel):
    """Schema de saída do diagnóstico do banco de dados."""

    connected: bool
    postgis_enabled: bool
    detail: str | None = None


class HealthResponse(BaseModel):
    """Schema de saída consolidado da saúde da API."""

    status: HealthState
    service: str
    environment: str
    database: DatabaseHealthResponse
    checked_at: datetime


def get_health_use_case(
    settings: Annotated[Settings, Depends(get_settings)],
) -> CheckHealthUseCase:
    """Fornece o caso de uso de saúde com suas dependências injetadas."""
    adapter = PostgresHealthAdapter(database_url=settings.database_url)
    return CheckHealthUseCase(
        db_health_port=adapter,
        service_name=settings.app_name,
        environment=settings.app_env,
    )


@router.get("/health", response_model=HealthResponse, summary="Verifica saúde da API")
@router.get("/api/v1/health", response_model=HealthResponse, summary="Verifica saúde da API v1")
def read_health(
    use_case: Annotated[CheckHealthUseCase, Depends(get_health_use_case)],
) -> HealthResponse:
    """Retorna o status operacional da API e da conexão com PostgreSQL/PostGIS."""
    health = use_case.execute()
    return HealthResponse(
        status=health.status,
        service=health.service,
        environment=health.environment,
        database=DatabaseHealthResponse(
            connected=health.database.connected,
            postgis_enabled=health.database.postgis_enabled,
            detail=health.database.detail,
        ),
        checked_at=health.checked_at,
    )
