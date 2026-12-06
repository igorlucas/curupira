from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum


class HealthState(StrEnum):
    """Representa os estados operacionais possíveis de um componente."""

    OK = "ok"
    DEGRADED = "degraded"
    DOWN = "down"


@dataclass(frozen=True, slots=True)
class DatabaseStatus:
    """Resultado da verificação de disponibilidade do banco geoespacial."""

    connected: bool
    postgis_enabled: bool = False
    detail: str | None = None


@dataclass(frozen=True, slots=True)
class SystemHealth:
    """Entidade de domínio para o diagnóstico de saúde do sistema."""

    status: HealthState
    service: str
    environment: str
    database: DatabaseStatus
    checked_at: datetime

    @classmethod
    def from_checks(
        cls,
        service: str,
        environment: str,
        database: DatabaseStatus,
    ) -> "SystemHealth":
        """Constrói o estado consolidado respeitando as regras de disponibilidade."""
        overall = (
            HealthState.OK
            if database.connected and database.postgis_enabled
            else HealthState.DEGRADED
        )
        return cls(
            status=overall,
            service=service,
            environment=environment,
            database=database,
            checked_at=datetime.now(UTC),
        )
