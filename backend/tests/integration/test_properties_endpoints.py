from fastapi.testclient import TestClient

from app.main import create_app
from app.presentation.api.v1.dependencies import get_audit_repo, get_property_repo, get_user_repo
from tests.integration.test_auth_privacy_endpoints import FakeAuditRepo, FakeUserRepo
from tests.unit.test_properties_use_cases import InMemoryPropertyRepo


def _build_client() -> TestClient:
    app = create_app()
    user_repo = FakeUserRepo()
    audit_repo = FakeAuditRepo()
    prop_repo = InMemoryPropertyRepo()
    app.dependency_overrides[get_user_repo] = lambda: user_repo
    app.dependency_overrides[get_audit_repo] = lambda: audit_repo
    app.dependency_overrides[get_property_repo] = lambda: prop_repo
    return TestClient(app)


def _register_and_login(client: TestClient, email: str) -> dict[str, str]:
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Produtor",
            "email": email,
            "password": "Password123",
            "lgpd_consent": True,
        },
    )
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "Password123"},
    )
    token = login.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_properties_crud_and_isolation() -> None:
    client = _build_client()
    headers_a = _register_and_login(client, "owner_a@fazenda.com")
    headers_b = _register_and_login(client, "owner_b@fazenda.com")

    # Create
    r_create = client.post(
        "/api/v1/properties",
        headers=headers_a,
        json={
            "name": "Fazenda Cassol",
            "total_area_ha": 27500.0,
            "latitude": -12.78,
            "longitude": -60.14,
        },
    )
    assert r_create.status_code == 201
    prop_id = r_create.json()["id"]

    # List for A vs B
    assert len(client.get("/api/v1/properties", headers=headers_a).json()) == 1
    assert len(client.get("/api/v1/properties", headers=headers_b).json()) == 0

    # Isolation on Get / Patch / Delete
    assert client.get(f"/api/v1/properties/{prop_id}", headers=headers_b).status_code == 404
    assert (
        client.patch(
            f"/api/v1/properties/{prop_id}", headers=headers_b, json={"name": "Hack"}
        ).status_code
        == 404
    )
    assert client.delete(f"/api/v1/properties/{prop_id}", headers=headers_b).status_code == 404

    # Update & Clear coordinates & Delete by owner A
    r_patch = client.patch(
        f"/api/v1/properties/{prop_id}",
        headers=headers_a,
        json={"name": "Fazenda Cassol Norte", "total_area_ha": 28000.0},
    )
    assert r_patch.status_code == 200
    assert r_patch.json()["name"] == "Fazenda Cassol Norte"
    assert r_patch.json()["latitude"] == -12.78

    r_clear = client.patch(
        f"/api/v1/properties/{prop_id}",
        headers=headers_a,
        json={"latitude": None, "longitude": None},
    )
    assert r_clear.status_code == 200
    assert r_clear.json()["latitude"] is None
    assert r_clear.json()["longitude"] is None

    assert client.delete(f"/api/v1/properties/{prop_id}", headers=headers_a).status_code == 204
    assert client.get(f"/api/v1/properties/{prop_id}", headers=headers_a).status_code == 404
