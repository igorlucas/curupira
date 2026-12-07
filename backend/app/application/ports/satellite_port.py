from dataclasses import dataclass
from datetime import date, datetime
from typing import Any, Protocol


class SatelliteCatalogError(Exception):
    """Erro ao consultar catálogo STAC ou ler recortes de bandas."""


@dataclass(frozen=True)
class SatelliteScene:
    """Metadados essenciais de uma cena Sentinel-2 L2A retornada pelo catálogo."""

    scene_id: str
    captured_at: datetime
    cloud_cover: float | None
    assets: dict[str, str]


@dataclass(frozen=True)
class BandClip:
    """Recorte matricial das bandas B04, B08, B11 e SCL sobre o polígono alvo."""

    b04: list[list[float]]
    b08: list[list[float]]
    b11: list[list[float]]
    scl: list[list[int]]


class SatelliteCatalogPort(Protocol):
    """Porta de leitura de catálogo STAC e recorte de bandas Sentinel-2 L2A."""

    def search_scenes(
        self,
        geometry_geojson: dict[str, Any],
        start_date: date,
        end_date: date,
        max_cloud_cover: float = 100.0,
    ) -> list[SatelliteScene]:
        """Busca cenas que intersectam o polígono no intervalo de datas."""
        ...

    def read_band_clip(
        self,
        scene: SatelliteScene,
        geometry_geojson: dict[str, Any],
    ) -> BandClip:
        """Lê apenas o recorte das bandas B04, B08, B11 e SCL para o polígono."""
        ...
