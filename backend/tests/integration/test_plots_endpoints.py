import json
from uuid import UUID

from fastapi.testclient import TestClient

from app.domain.plot import Plot
from app.domain.user import AuditLogEntry
from app.main import create_app
from app.presentation.api.v1.dependencies import (
    get_audit_repo,
    get_plot_repo,
    get_property_repo,
    get_user_repo,
)
from tests.integration.test_auth_privacy_endpoints import FakeAuditRepo, FakeUserRepo
from tests.unit.test_properties_use_cases import InMemoryPropertyRepo


class InMemoryPlotRepo:
    def __init__(self) -> None:
        self._plots: list[Plot] = []

    def create_many(
        self, plots: list[Plot], audit_entry: AuditLogEntry | None = None
    ) -> list[Plot]:
        self._plots.extend(plots)
        return plots

    def list_by_property(self, property_id: UUID) -> list[Plot]:
        return [p for p in self._plots if p.property_id == property_id]

    def get_by_id_for_property(self, plot_id: UUID, property_id: UUID) -> Plot | None:
        return next(
            (p for p in self._plots if p.id == plot_id and p.property_id == property_id), None
        )

    def update(self, plot: Plot, audit_entry: AuditLogEntry | None = None) -> Plot:
        for i, existing in enumerate(self._plots):
            if existing.id == plot.id and existing.property_id == plot.property_id:
                self._plots[i] = plot
                return plot
        return plot

    def delete_for_property(
        self, plot_id: UUID, property_id: UUID, audit_entry: AuditLogEntry | None = None
    ) -> bool:
        for i, existing in enumerate(self._plots):
            if existing.id == plot_id and existing.property_id == property_id:
                self._plots.pop(i)
                return True
        return False


def _build_client() -> TestClient:
    app = create_app()
    user_repo = FakeUserRepo()
    audit_repo = FakeAuditRepo()
    prop_repo = InMemoryPropertyRepo()
    plot_repo = InMemoryPlotRepo()
    app.dependency_overrides[get_user_repo] = lambda: user_repo
    app.dependency_overrides[get_audit_repo] = lambda: audit_repo
    app.dependency_overrides[get_property_repo] = lambda: prop_repo
    app.dependency_overrides[get_plot_repo] = lambda: plot_repo
    return TestClient(app)


def _setup_owner_and_property(client: TestClient) -> tuple[dict[str, str], str]:
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Produtor",
            "email": "geo@fazenda.com",
            "password": "Password123",
            "lgpd_consent": True,
        },
    )
    token = client.post(
        "/api/v1/auth/login",
        json={"email": "geo@fazenda.com", "password": "Password123"},
    ).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    prop_id = client.post(
        "/api/v1/properties",
        headers=headers,
        json={"name": "Fazenda Cassol"},
    ).json()["id"]
    return headers, prop_id


def test_import_geojson_and_draw_plot_endpoints() -> None:
    client = _build_client()
    headers, prop_id = _setup_owner_and_property(client)

    geojson = json.dumps(
        {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "properties": {"name": "Talhão 1"},
                    "geometry": {
                        "type": "Polygon",
                        "coordinates": [
                            [
                                [-60.15, -12.80],
                                [-60.14, -12.80],
                                [-60.14, -12.79],
                                [-60.15, -12.79],
                                [-60.15, -12.80],
                            ]
                        ],
                    },
                }
            ],
        }
    ).encode("utf-8")

    r_import = client.post(
        f"/api/v1/properties/{prop_id}/plots/import",
        headers=headers,
        files={"file": ("talhoes.geojson", geojson, "application/geo+json")},
    )
    assert r_import.status_code == 201
    assert r_import.json()[0]["name"] == "Talhão 1"
    assert r_import.json()[0]["input_source"] == "import"

    r_draw = client.post(
        f"/api/v1/properties/{prop_id}/plots",
        headers=headers,
        json={
            "name": "Talhão Desenhado",
            "geometry": {
                "type": "Polygon",
                "coordinates": [
                    [
                        [-60.16, -12.80],
                        [-60.15, -12.80],
                        [-60.15, -12.79],
                        [-60.16, -12.79],
                        [-60.16, -12.80],
                    ]
                ],
            },
        },
    )
    assert r_draw.status_code == 201
    assert r_draw.json()["input_source"] == "draw"

    r_list = client.get(f"/api/v1/properties/{prop_id}/plots", headers=headers)
    assert r_list.status_code == 200
    assert len(r_list.json()) == 2


def test_plot_outside_property_boundary_is_rejected() -> None:
    client = _build_client()
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Produtor",
            "email": "warn@fazenda.com",
            "password": "Password123",
            "lgpd_consent": True,
        },
    )
    token = client.post(
        "/api/v1/auth/login",
        json={"email": "warn@fazenda.com", "password": "Password123"},
    ).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    prop_res = client.post(
        "/api/v1/properties",
        headers=headers,
        json={
            "name": "Fazenda Limite",
            "total_area_ha": 50.0,
            "boundary": {
                "type": "Polygon",
                "coordinates": [
                    [
                        [-60.15, -12.80],
                        [-60.14, -12.80],
                        [-60.14, -12.79],
                        [-60.15, -12.79],
                        [-60.15, -12.80],
                    ]
                ],
            },
        },
    )
    assert prop_res.status_code == 201
    prop_id = prop_res.json()["id"]

    # Talhão fora do perímetro e acima de 50 ha -> 201 com warnings
    r_draw = client.post(
        f"/api/v1/properties/{prop_id}/plots",
        headers=headers,
        json={
            "name": "Talhão Externo",
            "geometry": {
                "type": "Polygon",
                "coordinates": [
                    [
                        [-60.20, -12.80],
                        [-60.19, -12.80],
                        [-60.19, -12.79],
                        [-60.20, -12.79],
                        [-60.20, -12.80],
                    ]
                ],
            },
        },
    )
    assert r_draw.status_code == 422
    assert "perímetro" in r_draw.json()["detail"]

    outside_geojson = (
        b'{"type":"FeatureCollection","features":[{"type":"Feature",'
        b'"properties":{"name":"Importado Externo"},'
        b'"geometry":{"type":"Polygon","coordinates":[[[-60.20,-12.80],[-60.19,-12.80],'
        b'[-60.19,-12.79],[-60.20,-12.79],[-60.20,-12.80]]]}}]}'
    )
    r_import = client.post(
        f"/api/v1/properties/{prop_id}/plots/import",
        headers=headers,
        files={"file": ("externo.geojson", outside_geojson, "application/geo+json")},
    )
    assert r_import.status_code == 422
    assert "perímetro" in r_import.json()["detail"]


def test_update_and_delete_plot_endpoints() -> None:
    client = _build_client()
    headers, prop_id = _setup_owner_and_property(client)

    r_create = client.post(
        f"/api/v1/properties/{prop_id}/plots",
        headers=headers,
        json={
            "name": "Talhão Original",
            "geometry": {
                "type": "Polygon",
                "coordinates": [
                    [
                        [-60.15, -12.80],
                        [-60.14, -12.80],
                        [-60.14, -12.79],
                        [-60.15, -12.79],
                        [-60.15, -12.80],
                    ]
                ],
            },
        },
    )
    assert r_create.status_code == 201
    plot_id = r_create.json()["id"]

    r_patch = client.patch(
        f"/api/v1/properties/{prop_id}/plots/{plot_id}",
        headers=headers,
        json={"name": "Talhão Renomeado"},
    )
    assert r_patch.status_code == 200
    assert r_patch.json()["name"] == "Talhão Renomeado"

    r_del = client.delete(f"/api/v1/properties/{prop_id}/plots/{plot_id}", headers=headers)
    assert r_del.status_code == 204
    assert client.get(f"/api/v1/properties/{prop_id}/plots", headers=headers).json() == []
