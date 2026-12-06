from fastapi.testclient import TestClient

from app.application.use_cases.check_health import CheckHealthUseCase
from app.domain.health import DatabaseStatus
from app.main import create_app
from app.presentation.api.v1.health import get_health_use_case


class InMemoryHealthyDB:
    def check_connection(self) -> DatabaseStatus:
        return DatabaseStatus(connected=True, postgis_enabled=True)


def test_health_endpoint_returns_expected_contract() -> None:
    app = create_app()
    app.dependency_overrides[get_health_use_case] = lambda: CheckHealthUseCase(
        db_health_port=InMemoryHealthyDB(),
        service_name="curupira-api",
        environment="test",
    )
    client = TestClient(app)

    response = client.get("/api/v1/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "curupira-api"
    assert payload["database"]["connected"] is True
    assert payload["database"]["postgis_enabled"] is True
