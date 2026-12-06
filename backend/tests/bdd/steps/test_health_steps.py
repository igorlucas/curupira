from fastapi.testclient import TestClient
from pytest_bdd import given, scenarios, then, when

from app.application.use_cases.check_health import CheckHealthUseCase
from app.domain.health import DatabaseStatus
from app.main import create_app
from app.presentation.api.v1.health import get_health_use_case

scenarios("../features/health_check.feature")


class FakeDBAdapter:
    def __init__(self, connected: bool, postgis_enabled: bool) -> None:
        self._status = DatabaseStatus(
            connected=connected,
            postgis_enabled=postgis_enabled,
        )

    def check_connection(self) -> DatabaseStatus:
        return self._status


@given("que o banco PostgreSQL com PostGIS está acessível", target_fixture="api_client")
def given_db_healthy() -> TestClient:
    app = create_app()
    app.dependency_overrides[get_health_use_case] = lambda: CheckHealthUseCase(
        db_health_port=FakeDBAdapter(connected=True, postgis_enabled=True),
        environment="bdd-test",
    )
    return TestClient(app)


@given("que o banco PostgreSQL está inacessível", target_fixture="api_client")
def given_db_down() -> TestClient:
    app = create_app()
    app.dependency_overrides[get_health_use_case] = lambda: CheckHealthUseCase(
        db_health_port=FakeDBAdapter(connected=False, postgis_enabled=False),
        environment="bdd-test",
    )
    return TestClient(app)


@when("solicito a verificação de saúde da API", target_fixture="health_response")
def when_request_health(api_client: TestClient) -> dict:
    response = api_client.get("/health")
    assert response.status_code == 200
    return response.json()


@then('o status retornado deve ser "ok"')
def then_status_ok(health_response: dict) -> None:
    assert health_response["status"] == "ok"


@then('o status retornado deve ser "degraded"')
def then_status_degraded(health_response: dict) -> None:
    assert health_response["status"] == "degraded"
