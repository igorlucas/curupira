from app.application.ports.health_port import DatabaseHealthPort
from app.domain.health import SystemHealth


class CheckHealthUseCase:
    """Caso de uso responsável por consolidar a saúde operacional da API."""

    def __init__(
        self,
        db_health_port: DatabaseHealthPort,
        service_name: str = "curupira-api",
        environment: str = "development",
    ) -> None:
        self._db_health_port = db_health_port
        self._service_name = service_name
        self._environment = environment

    def execute(self) -> SystemHealth:
        """Consulta as dependências essenciais e retorna o estado consolidado."""
        db_status = self._db_health_port.check_connection()
        return SystemHealth.from_checks(
            service=self._service_name,
            environment=self._environment,
            database=db_status,
        )
