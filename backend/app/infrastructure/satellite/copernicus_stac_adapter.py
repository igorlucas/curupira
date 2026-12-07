import time
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from typing import Any

from app.application.ports.satellite_port import (
    BandClip,
    SatelliteCatalogError,
    SatelliteCatalogPort,
    SatelliteScene,
)

DEFAULT_COPERNICUS_STAC_URL = "https://earth-search.aws.element84.com/v1"
DEFAULT_COLLECTION = "sentinel-2-l2a"
REQUIRED_BANDS = ("B04", "B08", "B11", "SCL")
BAND_ASSET_ALIASES: dict[str, tuple[str, ...]] = {
    "B04": ("B04", "red"),
    "B08": ("B08", "nir"),
    "B11": ("B11", "swir16"),
    "SCL": ("SCL", "scl"),
}


class CopernicusSTACAdapter(SatelliteCatalogPort):
    """Adaptador STAC Copernicus para busca e leitura recortada (COG) Sentinel-2 L2A."""

    def __init__(
        self,
        stac_url: str = DEFAULT_COPERNICUS_STAC_URL,
        collection: str = DEFAULT_COLLECTION,
        max_retries: int = 3,
        base_delay_seconds: float = 1.0,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        self._stac_url = stac_url
        self._collection = collection
        self._max_retries = max_retries
        self._base_delay_seconds = base_delay_seconds
        self._sleep_fn = sleep_fn

    def _with_retry(self, operation: Callable[[], Any]) -> Any:
        last_exc: Exception | None = None
        for attempt in range(self._max_retries):
            try:
                return operation()
            except Exception as exc:
                last_exc = exc
                if attempt + 1 < self._max_retries:
                    delay = self._base_delay_seconds * (2**attempt)
                    self._sleep_fn(delay)
        raise SatelliteCatalogError(
            f"Falha ao acessar catálogo/raster Copernicus após {self._max_retries} tentativas."
        ) from last_exc

    def search_scenes(
        self,
        geometry_geojson: dict[str, Any],
        start_date: date,
        end_date: date,
        max_cloud_cover: float = 100.0,
    ) -> list[SatelliteScene]:
        from pystac_client import Client

        end_exclusive = (end_date + timedelta(days=1)).isoformat()
        datetime_range = f"{start_date.isoformat()}T00:00:00Z/{end_exclusive}T00:00:00Z"

        def _query() -> list[SatelliteScene]:
            client = Client.open(self._stac_url)
            search = client.search(
                collections=[self._collection],
                intersects=geometry_geojson,
                datetime=datetime_range,
                query={"eo:cloud_cover": {"lte": max_cloud_cover}},
            )
            scenes: list[SatelliteScene] = []
            for item in search.items():
                dt = item.datetime or datetime.now(UTC)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=UTC)
                assets: dict[str, str] = {}
                for band in REQUIRED_BANDS:
                    for alias in BAND_ASSET_ALIASES[band]:
                        if alias in item.assets:
                            assets[band] = item.assets[alias].href
                            break
                cloud_cover = item.properties.get("eo:cloud_cover")
                scenes.append(
                    SatelliteScene(
                        scene_id=item.id,
                        captured_at=dt,
                        cloud_cover=float(cloud_cover) if cloud_cover is not None else None,
                        assets=assets,
                    )
                )
            return scenes

        return self._with_retry(_query)

    def read_band_clip(
        self,
        scene: SatelliteScene,
        geometry_geojson: dict[str, Any],
    ) -> BandClip:
        import numpy as np
        import rasterio
        from rasterio.enums import Resampling
        from rasterio.mask import mask
        from rasterio.warp import reproject, transform_geom

        missing = [band for band in REQUIRED_BANDS if band not in scene.assets]
        if missing:
            raise SatelliteCatalogError(
                f"Cena {scene.scene_id} sem bandas obrigatórias: {', '.join(missing)}"
            )

        def _clip_band(href: str) -> tuple[Any, Any, Any]:
            with rasterio.open(href) as src:
                geom_in_src_crs = (
                    transform_geom("EPSG:4326", src.crs, geometry_geojson)
                    if src.crs is not None
                    else geometry_geojson
                )
                out_image, out_transform = mask(
                    src, [geom_in_src_crs], crop=True, filled=True
                )
                return out_image[0], out_transform, src.crs

        def _align_to_reference(
            band_data: Any,
            src_transform: Any,
            src_crs: Any,
            ref_shape: tuple[int, int],
            ref_transform: Any,
            ref_crs: Any,
            is_scl: bool = False,
        ) -> list[list[float]] | list[list[int]]:
            if (
                band_data.shape != ref_shape
                or src_transform != ref_transform
                or src_crs != ref_crs
            ):
                dst = np.empty(ref_shape, dtype=band_data.dtype)
                reproject(
                    source=band_data,
                    destination=dst,
                    src_transform=src_transform,
                    src_crs=src_crs,
                    dst_transform=ref_transform,
                    dst_crs=ref_crs,
                    resampling=Resampling.nearest if is_scl else Resampling.bilinear,
                )
                band_data = dst
            if is_scl:
                return [[int(v) for v in row] for row in band_data]
            return [[float(v) for v in row] for row in band_data]

        def _read_all() -> BandClip:
            b04_raw, ref_transform, ref_crs = _clip_band(scene.assets["B04"])
            ref_shape = (int(b04_raw.shape[0]), int(b04_raw.shape[1]))
            b04 = [[float(v) for v in row] for row in b04_raw]

            b08_raw, b08_tx, b08_crs = _clip_band(scene.assets["B08"])
            b08 = _align_to_reference(
                b08_raw, b08_tx, b08_crs, ref_shape, ref_transform, ref_crs
            )

            b11_raw, b11_tx, b11_crs = _clip_band(scene.assets["B11"])
            b11 = _align_to_reference(
                b11_raw, b11_tx, b11_crs, ref_shape, ref_transform, ref_crs
            )

            scl_raw, scl_tx, scl_crs = _clip_band(scene.assets["SCL"])
            scl = _align_to_reference(
                scl_raw, scl_tx, scl_crs, ref_shape, ref_transform, ref_crs, is_scl=True
            )

            return BandClip(b04=b04, b08=b08, b11=b11, scl=scl)  # type: ignore[arg-type]

        return self._with_retry(_read_all)
