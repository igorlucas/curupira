from app.application.use_cases.check_health import CheckHealthUseCase
from app.domain.health import DatabaseStatus, HealthState


class StubDatabaseHealthAdapter:
    """Stub determinístico para testes unitários isolados de infraestrutura."""

    def __init__(self, status: DatabaseStatus) -> None:
        self._status = status

    def check_connection(self) -> DatabaseStatus:
        return self._status


def test_health_returns_ok_when_postgres_and_postgis_are_ready() -> None:
    use_case = CheckHealthUseCase(
        db_health_port=StubDatabaseHealthAdapter(
            DatabaseStatus(connected=True, postgis_enabled=True)
        ),
        service_name="curupira-api",
        environment="test",
    )

    result = use_case.execute()

    assert result.status == HealthState.OK
    assert result.service == "curupira-api"
    assert result.database.connected is True
    assert result.database.postgis_enabled is True


def test_health_returns_degraded_when_postgis_is_missing() -> None:
    use_case = CheckHealthUseCase(
        db_health_port=StubDatabaseHealthAdapter(
            DatabaseStatus(connected=True, postgis_enabled=False)
        ),
    )

    result = use_case.execute()

    assert result.status == HealthState.DEGRADED
    assert result.database.connected is True
    assert result.database.postgis_enabled is False


def test_health_returns_degraded_when_database_is_unreachable() -> None:
    use_case = CheckHealthUseCase(
        db_health_port=StubDatabaseHealthAdapter(
            DatabaseStatus(connected=False, postgis_enabled=False, detail="OperationalError")
        ),
    )

    result = use_case.execute()

    assert result.status == HealthState.DEGRADED
    assert result.database.detail == "OperationalError"
