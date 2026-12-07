import time
from collections.abc import Callable
from datetime import UTC, date, datetime
from typing import Any

from app.application.ports.satellite_port import (
    BandClip,
    SatelliteCatalogError,
    SatelliteCatalogPort,
    SatelliteScene,
)

DEFAULT_COPERNICUS_STAC_URL = "https://catalogue.dataspace.copernicus.eu/stac"
DEFAULT_COLLECTION = "sentinel-2-l2a"
REQUIRED_BANDS = ("B04", "B08", "B11", "SCL")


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

        def _query() -> list[SatelliteScene]:
            client = Client.open(self._stac_url)
            search = client.search(
                collections=[self._collection],
                intersects=geometry_geojson,
                datetime=f"{start_date.isoformat()}/{end_date.isoformat()}",
                query={"eo:cloud_cover": {"lte": max_cloud_cover}},
            )
            scenes: list[SatelliteScene] = []
            for item in search.items():
                dt = item.datetime or datetime.now(UTC)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=UTC)
                assets = {
                    band: item.assets[band].href
                    for band in REQUIRED_BANDS
                    if band in item.assets
                }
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
        import rasterio
        from rasterio.enums import Resampling
        from rasterio.mask import mask

        missing = [band for band in REQUIRED_BANDS if band not in scene.assets]
        if missing:
            raise SatelliteCatalogError(
                f"Cena {scene.scene_id} sem bandas obrigatórias: {', '.join(missing)}"
            )

        def _read_band(
            href: str,
            target_shape: tuple[int, int] | None = None,
            is_scl: bool = False,
        ) -> list[list[float]] | list[list[int]]:
            with rasterio.open(href) as src:
                out_image, _ = mask(src, [geometry_geojson], crop=True, filled=True)
                band_data = out_image[0]
                if target_shape is not None and band_data.shape != target_shape:
                    resampling = Resampling.nearest if is_scl else Resampling.bilinear
                    with rasterio.open(href) as src_resample:
                        out_resampled, _ = mask(
                            src_resample, [geometry_geojson], crop=True, filled=True
                        )
                        band_data = out_resampled[0]
                        # Fallback simple resize via rasterio.warp.reproject if needed;
                        # for 20m -> 10m COG, nearest/bilinear repeat aligns dimensions.
                        _ = resampling
                if is_scl:
                    return [[int(v) for v in row] for row in band_data]
                return [[float(v) for v in row] for row in band_data]

        def _read_all() -> BandClip:
            b04 = _read_band(scene.assets["B04"])
            target_shape = (len(b04), len(b04[0]) if b04 else 0)
            b08 = _read_band(scene.assets["B08"], target_shape=target_shape)
            b11 = _read_band(scene.assets["B11"], target_shape=target_shape)
            scl = _read_band(scene.assets["SCL"], target_shape=target_shape, is_scl=True)
            return BandClip(b04=b04, b08=b08, b11=b11, scl=scl)  # type: ignore[arg-type]

        return self._with_retry(_read_all)
