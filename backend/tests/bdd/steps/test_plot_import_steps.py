import json

from pytest_bdd import given, scenarios, then, when

from tests.integration.test_plots_endpoints import _build_client, _setup_owner_and_property

scenarios("../features/plot_import.feature")


@given("que possuo uma propriedade cadastrada e autenticada", target_fixture="geo_ctx")
def given_property_owner() -> dict:
    client = _build_client()
    headers, prop_id = _setup_owner_and_property(client)
    return {"client": client, "headers": headers, "prop_id": prop_id}


@when('envio um arquivo GeoJSON válido com o "Talhão 7"', target_fixture="import_response")
def when_upload_geojson(geo_ctx: dict):
    geojson = json.dumps(
        {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "properties": {"name": "Talhão 7"},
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
    return geo_ctx["client"].post(
        f"/api/v1/properties/{geo_ctx['prop_id']}/plots/import",
        headers=geo_ctx["headers"],
        files={"file": ("talhao7.geojson", geojson, "application/geo+json")},
    )


@then("o sistema salva o talhão com área em hectares calculada e código 201")
def then_plot_saved(import_response) -> None:
    assert import_response.status_code == 201
    data = import_response.json()
    assert data[0]["name"] == "Talhão 7"
    assert data[0]["area_ha"] > 0
