import io
import json
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

import shapefile
from pyproj import CRS, Geod, Transformer
from shapely.geometry import MultiPolygon, Polygon, mapping, shape
from shapely.ops import transform as shapely_transform

from app.application.ports.plot_port import PlotFileParserPort
from app.domain.plot import (
    InvalidPlotGeometryError,
    ParsedPlotGeometry,
    UnsupportedPlotFormatError,
)

WGS84_GEOD = Geod(ellps="WGS84")


def _validate_rings_closed_and_no_antimeridian(geojson: dict[str, Any]) -> None:
    """Garante que anéis GeoJSON estejam fechados e não cruzem o antimeridiano."""
    geo_type = geojson.get("type")
    coords = geojson.get("coordinates")
    if not isinstance(coords, list):
        return
    polygons = [coords] if geo_type == "Polygon" else coords if geo_type == "MultiPolygon" else []
    for poly in polygons:
        if not isinstance(poly, list):
            continue
        for ring in poly:
            if not isinstance(ring, list) or len(ring) < 4:
                raise InvalidPlotGeometryError(
                    "Polígono inválido (anel deve possuir ao menos 4 vértices)."
                )
            for pt in ring:
                if not isinstance(pt, (list, tuple)) or len(pt) < 2:
                    raise InvalidPlotGeometryError("Vértice de polígono inválido.")
                try:
                    float(pt[0])
                    float(pt[1])
                except (TypeError, ValueError) as exc:
                    raise InvalidPlotGeometryError(
                        "Coordenadas do polígono devem ser numéricas."
                    ) from exc
            if ring[0][:2] != ring[-1][:2]:
                raise InvalidPlotGeometryError(
                    "Polígono inválido (anel aberto: primeiro e último vértices devem coincidir)."
                )
            for idx in range(len(ring) - 1):
                if abs(float(ring[idx + 1][0]) - float(ring[idx][0])) > 180.0:
                    raise InvalidPlotGeometryError(
                        "Polígono cruza o antimeridiano (±180°); divida a geometria."
                    )


def validate_and_normalize_geometry(
    name: str,
    geojson: dict[str, Any],
    source_crs: str | None = None,
) -> ParsedPlotGeometry:
    """Valida polígono, reprojeta para EPSG:4326 se necessário e calcula área geodésica."""
    _validate_rings_closed_and_no_antimeridian(geojson)
    try:
        geom = shape(geojson)
    except Exception as exc:
        raise InvalidPlotGeometryError(f"Geometria GeoJSON inválida: {exc}") from exc

    if geom.is_empty or geom.geom_type not in {"Polygon", "MultiPolygon"}:
        raise InvalidPlotGeometryError("Apenas geometrias Polygon ou MultiPolygon são aceitas.")

    if source_crs:
        try:
            src = CRS.from_user_input(source_crs)
            dst = CRS.from_epsg(4326)
            if src != dst:
                transformer = Transformer.from_crs(src, dst, always_xy=True)
                geom = shapely_transform(transformer.transform, geom)
        except Exception as exc:
            raise InvalidPlotGeometryError(f"CRS de origem inválido: {exc}") from exc

    if not geom.is_valid:
        raise InvalidPlotGeometryError("Polígono inválido (possui auto-interseção ou anel aberto).")

    minx, miny, maxx, maxy = geom.bounds
    if not (-180.0 <= minx <= 180.0 and -180.0 <= maxx <= 180.0):
        raise InvalidPlotGeometryError("Longitude fora dos limites [-180, 180].")
    if not (-90.0 <= miny <= 90.0 and -90.0 <= maxy <= 90.0):
        raise InvalidPlotGeometryError("Latitude fora dos limites [-90, 90].")

    area_m2, _ = WGS84_GEOD.geometry_area_perimeter(geom)
    area_ha = round(abs(area_m2) / 10_000.0, 4)
    if area_ha <= 0:
        raise InvalidPlotGeometryError("Área do talhão deve ser maior que zero.")

    clean_name = name.strip() or "Talhão sem nome"
    return ParsedPlotGeometry(
        name=clean_name,
        geometry_geojson=mapping(geom),
        area_ha=area_ha,
    )


class GeoJSONPlotParser:
    """Parser para arquivos GeoJSON (.geojson / .json)."""

    def parse(self, content: bytes) -> list[ParsedPlotGeometry]:
        try:
            data = json.loads(content.decode("utf-8"))
        except Exception as exc:
            raise InvalidPlotGeometryError(f"Arquivo GeoJSON inválido: {exc}") from exc

        if not isinstance(data, dict):
            raise InvalidPlotGeometryError("Estrutura GeoJSON inválida.")

        geo_type = data.get("type")
        if geo_type == "FeatureCollection":
            features = data.get("features")
            if not isinstance(features, list) or not features:
                raise InvalidPlotGeometryError(
                    "FeatureCollection deve conter uma lista de talhões."
                )
            results: list[ParsedPlotGeometry] = []
            for idx, feat in enumerate(features, start=1):
                if not isinstance(feat, dict):
                    raise InvalidPlotGeometryError(
                        f"Feature na posição {idx} deve ser um objeto GeoJSON válido."
                    )
                results.append(
                    validate_and_normalize_geometry(
                        name=self._extract_name(feat.get("properties"), idx),
                        geojson=feat.get("geometry") or {},
                    )
                )
            return results
        if geo_type == "Feature":
            return [
                validate_and_normalize_geometry(
                    name=self._extract_name(data.get("properties"), 1),
                    geojson=data.get("geometry") or {},
                )
            ]
        if geo_type in {"Polygon", "MultiPolygon"}:
            return [validate_and_normalize_geometry(name="Talhão 1", geojson=data)]

        raise InvalidPlotGeometryError(f"Tipo GeoJSON não suportado: {geo_type}")

    @staticmethod
    def _extract_name(props: dict[str, Any] | None, index: int) -> str:
        if isinstance(props, dict):
            for key in ("name", "nome", "talhao", "id"):
                val = props.get(key)
                if val is not None and str(val).strip():
                    return str(val).strip()
        return f"Talhão {index}"


class KMLPlotParser:
    """Parser para arquivos KML (.kml)."""

    def parse(self, content: bytes) -> list[ParsedPlotGeometry]:
        try:
            root = ET.fromstring(content.decode("utf-8"))
        except Exception as exc:
            raise InvalidPlotGeometryError(f"Arquivo KML inválido: {exc}") from exc

        placemarks = [el for el in root.iter() if el.tag.endswith("Placemark")]
        if not placemarks:
            raise InvalidPlotGeometryError("Nenhum Placemark encontrado no KML.")

        results: list[ParsedPlotGeometry] = []
        for idx, placemark in enumerate(placemarks, start=1):
            name_el = next((el for el in placemark.iter() if el.tag.endswith("name")), None)
            name = name_el.text.strip() if name_el is not None and name_el.text else f"Talhão {idx}"

            polygon_els = [el for el in placemark.iter() if el.tag.endswith("Polygon")]
            if not polygon_els:
                raise InvalidPlotGeometryError(f"Placemark '{name}' não contém um Polygon.")

            polygons: list[Polygon] = []
            for poly_el in polygon_els:
                outer_el = next(
                    (el for el in poly_el.iter() if el.tag.endswith("outerBoundaryIs")), None
                )
                outer_coord_el = (
                    next((el for el in outer_el.iter() if el.tag.endswith("coordinates")), None)
                    if outer_el is not None
                    else next(
                        (el for el in poly_el.iter() if el.tag.endswith("coordinates")), None
                    )
                )
                if outer_coord_el is None or not outer_coord_el.text:
                    raise InvalidPlotGeometryError(f"Placemark '{name}' sem coordenadas.")
                outer_coords = self._parse_coords(outer_coord_el.text)

                holes: list[list[tuple[float, float]]] = []
                for inner_el in poly_el.iter():
                    if inner_el.tag.endswith("innerBoundaryIs"):
                        inner_coord = next(
                            (
                                el
                                for el in inner_el.iter()
                                if el.tag.endswith("coordinates")
                            ),
                            None,
                        )
                        if inner_coord is not None and inner_coord.text:
                            holes.append(self._parse_coords(inner_coord.text))

                try:
                    polygons.append(Polygon(shell=outer_coords, holes=holes or None))
                except Exception as exc:
                    raise InvalidPlotGeometryError(f"Polígono KML inválido: {exc}") from exc

            geom = polygons[0] if len(polygons) == 1 else MultiPolygon(polygons)
            results.append(validate_and_normalize_geometry(name=name, geojson=mapping(geom)))

        return results

    @staticmethod
    def _parse_coords(raw_text: str) -> list[tuple[float, float]]:
        coords: list[tuple[float, float]] = []
        for token in raw_text.strip().split():
            parts = token.split(",")
            if len(parts) < 2:
                raise InvalidPlotGeometryError(f"Coordenada KML inválida: '{token}'")
            try:
                lon, lat = float(parts[0]), float(parts[1])
            except ValueError as exc:
                raise InvalidPlotGeometryError(f"Coordenada KML inválida: '{token}'") from exc
            coords.append((lon, lat))
        return coords


class ShapefileZipPlotParser:
    """Parser para Shapefile compactado em .zip (.shp + opcional .dbf/.prj)."""

    def parse(self, content: bytes) -> list[ParsedPlotGeometry]:
        try:
            zf = zipfile.ZipFile(io.BytesIO(content))
        except Exception as exc:
            raise InvalidPlotGeometryError(f"Arquivo ZIP de Shapefile inválido: {exc}") from exc

        with zf:
            names = zf.namelist()
            shp_name = next((n for n in names if n.lower().endswith(".shp")), None)
            if not shp_name:
                raise InvalidPlotGeometryError("Arquivo .shp não encontrado dentro do .zip.")

            dbf_name = next((n for n in names if n.lower().endswith(".dbf")), None)
            prj_name = next((n for n in names if n.lower().endswith(".prj")), None)

            max_uncompressed = 50 * 1024 * 1024  # 50 MB
            total_uncompressed = 0
            for member_name in (shp_name, dbf_name, prj_name):
                if member_name:
                    info = zf.getinfo(member_name)
                    total_uncompressed += info.file_size
                    if info.file_size > max_uncompressed or total_uncompressed > max_uncompressed:
                        raise InvalidPlotGeometryError(
                            "Arquivo Shapefile descompactado excede o limite de 50 MB."
                        )

            try:
                shp_stream = io.BytesIO(zf.read(shp_name))
                dbf_stream = io.BytesIO(zf.read(dbf_name)) if dbf_name else None
                source_crs = (
                    zf.read(prj_name).decode("utf-8", errors="ignore") if prj_name else None
                )

                reader = shapefile.Reader(shp=shp_stream, dbf=dbf_stream)
                if len(reader) == 0:
                    raise InvalidPlotGeometryError("Shapefile não contém registros.")

                field_names = [f[0].lower() for f in reader.fields[1:]] if dbf_stream else []
                results: list[ParsedPlotGeometry] = []
                for idx, shape_rec in enumerate(reader.iterShapeRecords(), start=1):
                    name = f"Talhão {idx}"
                    if field_names:
                        rec_dict = dict(zip(field_names, shape_rec.record, strict=False))
                        for key in ("name", "nome", "talhao"):
                            val = rec_dict.get(key)
                            if val is not None and str(val).strip():
                                name = str(val).strip()
                                break
                    results.append(
                        validate_and_normalize_geometry(
                            name=name,
                            geojson=shape_rec.shape.__geo_interface__,
                            source_crs=source_crs,
                        )
                    )
                return results
            except InvalidPlotGeometryError:
                raise
            except Exception as exc:
                raise InvalidPlotGeometryError(f"Shapefile inválido ou corrompido: {exc}") from exc


class PlotParserFactory:
    """Fábrica de parsers geoespaciais baseada na extensão do arquivo."""

    _PARSERS: dict[str, type[PlotFileParserPort]] = {
        ".geojson": GeoJSONPlotParser,
        ".json": GeoJSONPlotParser,
        ".kml": KMLPlotParser,
        ".zip": ShapefileZipPlotParser,
    }

    def get_parser(self, filename: str) -> PlotFileParserPort:
        ext = Path(filename).suffix.lower()
        parser_cls = self._PARSERS.get(ext)
        if parser_cls is None:
            raise UnsupportedPlotFormatError(
                f"Formato '{ext or 'desconhecido'}' não suportado. "
                "Use GeoJSON, KML ou Shapefile (.zip)."
            )
        return parser_cls()
