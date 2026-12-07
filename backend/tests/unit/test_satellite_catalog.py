import sys
from datetime import UTC, date, datetime
from types import SimpleNamespace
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


def test_copernicus_adapter_search_scenes_uses_rfc3339_bounds_and_maps_items(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured_search: dict[str, Any] = {}

    class FakeSearch:
        def items(self) -> list[Any]:
            return [
                SimpleNamespace(
                    id="S2A_20261130",
                    datetime=datetime(2026, 11, 30, 13, 15, tzinfo=UTC),
                    properties={"eo:cloud_cover": 12.5},
                    assets={
                        "B04": SimpleNamespace(href="https://stac/b04.tif"),
                        "B08": SimpleNamespace(href="https://stac/b08.tif"),
                        "B11": SimpleNamespace(href="https://stac/b11.tif"),
                        "SCL": SimpleNamespace(href="https://stac/scl.tif"),
                    },
                )
            ]

    class FakeClient:
        def search(self, **kwargs: Any) -> FakeSearch:
            captured_search.update(kwargs)
            return FakeSearch()

    fake_pystac = SimpleNamespace(Client=SimpleNamespace(open=lambda _url: FakeClient()))
    monkeypatch.setitem(sys.modules, "pystac_client", fake_pystac)

    adapter = CopernicusSTACAdapter(max_retries=1)
    scenes = adapter.search_scenes(
        geometry_geojson={"type": "Polygon", "coordinates": []},
        start_date=date(2026, 11, 1),
        end_date=date(2026, 11, 30),
        max_cloud_cover=25.0,
    )

    assert captured_search["datetime"] == "2026-11-01T00:00:00Z/2026-11-30T23:59:59Z"
    assert captured_search["query"] == {"eo:cloud_cover": {"lte": 25.0}}
    assert len(scenes) == 1
    assert scenes[0].scene_id == "S2A_20261130"
    assert scenes[0].cloud_cover == 12.5


def test_copernicus_adapter_read_band_clip_transforms_crs_and_resamples_20m_bands(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakeArray:
        def __init__(self, rows: list[list[float | int]], dtype: str = "float32") -> None:
            self._rows = rows
            self.shape = (len(rows), len(rows[0]) if rows else 0)
            self.dtype = dtype

        def __iter__(self):
            return iter(self._rows)

    class FakeNumpy:
        @staticmethod
        def empty(shape: tuple[int, int], dtype: str = "float32") -> FakeArray:
            return FakeArray([[0 for _ in range(shape[1])] for _ in range(shape[0])], dtype=dtype)

    transform_calls: list[tuple[str, str]] = []
    reproject_calls: list[tuple[tuple[int, int], Any]] = []

    class FakeSrc:
        def __init__(self, href: str) -> None:
            self.href = href
            self.crs = "EPSG:32722"

        def __enter__(self) -> "FakeSrc":
            return self

        def __exit__(self, *_args: Any) -> None:
            return None

    def fake_mask(
        src: FakeSrc, shapes: list[Any], crop: bool, filled: bool
    ) -> tuple[list[FakeArray], str]:
        if src.href in {"b04.tif", "b08.tif"}:
            return [FakeArray([[0.1, 0.2], [0.3, 0.4]])], f"tx-{src.href}"
        # 20m bands (B11, SCL) have smaller 1x1 shape before resampling to 2x2
        return [FakeArray([[4]], dtype="uint8")], f"tx-{src.href}"

    def fake_transform_geom(src_crs: str, dst_crs: str, geom: dict[str, Any]) -> dict[str, Any]:
        transform_calls.append((src_crs, dst_crs))
        return {"type": "Polygon", "coordinates": [], "crs": dst_crs}

    def fake_reproject(**kwargs: Any) -> None:
        dst: FakeArray = kwargs["destination"]
        reproject_calls.append((dst.shape, kwargs["resampling"]))
        dst._rows = [[9, 9], [9, 9]]

    fake_rasterio = SimpleNamespace(
        open=lambda href: FakeSrc(href),
        enums=SimpleNamespace(Resampling=SimpleNamespace(nearest="nearest", bilinear="bilinear")),
        mask=SimpleNamespace(mask=fake_mask),
        warp=SimpleNamespace(reproject=fake_reproject, transform_geom=fake_transform_geom),
    )
    monkeypatch.setitem(sys.modules, "numpy", FakeNumpy())
    monkeypatch.setitem(sys.modules, "rasterio", fake_rasterio)
    monkeypatch.setitem(sys.modules, "rasterio.enums", fake_rasterio.enums)
    monkeypatch.setitem(sys.modules, "rasterio.mask", fake_rasterio.mask)
    monkeypatch.setitem(sys.modules, "rasterio.warp", fake_rasterio.warp)

    scene = SatelliteScene(
        scene_id="S2A_TEST",
        captured_at=datetime(2026, 11, 10, 10, 0, tzinfo=UTC),
        cloud_cover=5.0,
        assets={"B04": "b04.tif", "B08": "b08.tif", "B11": "b11.tif", "SCL": "scl.tif"},
    )
    clip = CopernicusSTACAdapter(max_retries=1).read_band_clip(
        scene, {"type": "Polygon", "coordinates": []}
    )

    assert transform_calls == [("EPSG:4326", "EPSG:32722")] * 4
    assert reproject_calls == [((2, 2), "bilinear"), ((2, 2), "nearest")]
    assert len(clip.b04) == 2 and len(clip.b04[0]) == 2
    assert len(clip.b11) == 2 and len(clip.b11[0]) == 2
    assert len(clip.scl) == 2 and len(clip.scl[0]) == 2
