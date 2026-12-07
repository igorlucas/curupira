from datetime import UTC, date, datetime
from typing import Any

import pytest

from app.application.ports.satellite_port import (
    BandClip,
    SatelliteCatalogError,
    SatelliteCatalogPort,
    SatelliteScene,
)
from app.infrastructure.satellite.copernicus_stac_adapter import CopernicusSTACAdapter


class MockSatelliteAdapter(SatelliteCatalogPort):
    """Adaptador fake em memória para testes de contrato sem acesso de rede."""

    def __init__(self, scenes: list[SatelliteScene], clip: BandClip) -> None:
        self._scenes = scenes
        self._clip = clip

    def search_scenes(
        self,
        geometry_geojson: dict[str, Any],
        start_date: date,
        end_date: date,
        max_cloud_cover: float = 100.0,
    ) -> list[SatelliteScene]:
        return [
            s
            for s in self._scenes
            if start_date <= s.captured_at.date() <= end_date
            and (s.cloud_cover is None or s.cloud_cover <= max_cloud_cover)
        ]

    def read_band_clip(
        self,
        scene: SatelliteScene,
        geometry_geojson: dict[str, Any],
    ) -> BandClip:
        return self._clip


def test_mock_satellite_adapter_filters_by_date_and_cloud_cover() -> None:
    scenes = [
        SatelliteScene(
            scene_id="S2A_OK",
            captured_at=datetime(2026, 11, 10, 10, 0, tzinfo=UTC),
            cloud_cover=15.0,
            assets={"B04": "b04.tif", "B08": "b08.tif", "B11": "b11.tif", "SCL": "scl.tif"},
        ),
        SatelliteScene(
            scene_id="S2A_CLOUDY",
            captured_at=datetime(2026, 11, 12, 10, 0, tzinfo=UTC),
            cloud_cover=85.0,
            assets={"B04": "b04.tif", "B08": "b08.tif", "B11": "b11.tif", "SCL": "scl.tif"},
        ),
    ]
    clip = BandClip(b04=[[0.1]], b08=[[0.6]], b11=[[0.2]], scl=[[4]])
    adapter = MockSatelliteAdapter(scenes=scenes, clip=clip)

    found = adapter.search_scenes(
        geometry_geojson={"type": "Polygon", "coordinates": []},
        start_date=date(2026, 11, 1),
        end_date=date(2026, 11, 30),
        max_cloud_cover=30.0,
    )
    assert [s.scene_id for s in found] == ["S2A_OK"]
    assert adapter.read_band_clip(found[0], {"type": "Polygon", "coordinates": []}) == clip


def test_copernicus_adapter_retries_with_exponential_backoff_and_succeeds() -> None:
    delays: list[float] = []
    adapter = CopernicusSTACAdapter(
        max_retries=3,
        base_delay_seconds=0.5,
        sleep_fn=delays.append,
    )
    attempts = {"count": 0}

    def flaky_op() -> str:
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise RuntimeError("Copernicus 503")
        return "ok"

    result = adapter._with_retry(flaky_op)
    assert result == "ok"
    assert attempts["count"] == 3
    assert delays == [0.5, 1.0]


def test_copernicus_adapter_raises_satellite_catalog_error_after_max_retries() -> None:
    delays: list[float] = []
    adapter = CopernicusSTACAdapter(
        max_retries=3,
        base_delay_seconds=0.25,
        sleep_fn=delays.append,
    )

    def always_fails() -> None:
        raise TimeoutError("Copernicus timeout")

    with pytest.raises(SatelliteCatalogError, match="após 3 tentativas"):
        adapter._with_retry(always_fails)
    assert delays == [0.25, 0.5]
