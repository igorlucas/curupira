import io
import json
import zipfile

import pytest
import shapefile

from app.domain.plot import InvalidPlotGeometryError, UnsupportedPlotFormatError
from app.infrastructure.geo.plot_parsers import PlotParserFactory

SAMPLE_RING = [
    [-60.15, -12.80],
    [-60.14, -12.80],
    [-60.14, -12.79],
    [-60.15, -12.79],
    [-60.15, -12.80],
]


def test_geojson_parser_extracts_name_and_computes_area_ha() -> None:
    payload = json.dumps(
        {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "properties": {"name": "Talhão 7"},
                    "geometry": {"type": "Polygon", "coordinates": [SAMPLE_RING]},
                }
            ],
        }
    ).encode("utf-8")

    parser = PlotParserFactory().get_parser("talhoes.geojson")
    plots = parser.parse(payload)

    assert len(plots) == 1
    assert plots[0].name == "Talhão 7"
    assert plots[0].area_ha > 100.0


def test_kml_parser_reads_placemark_polygon() -> None:
    coords_str = " ".join(f"{lon},{lat},0" for lon, lat in SAMPLE_RING)
    kml = f"""<?xml version="1.0" encoding="UTF-8"?>
    <kml xmlns="http://www.opengis.net/kml/2.2">
      <Document>
        <Placemark>
          <name>Talhão KML</name>
          <Polygon>
            <outerBoundaryIs><LinearRing><coordinates>{coords_str}</coordinates></LinearRing></outerBoundaryIs>
          </Polygon>
        </Placemark>
      </Document>
    </kml>""".encode()

    parser = PlotParserFactory().get_parser("area.kml")
    plots = parser.parse(kml)

    assert len(plots) == 1
    assert plots[0].name == "Talhão KML"
    assert plots[0].area_ha > 100.0


def test_shapefile_zip_parser_reads_shp_and_dbf() -> None:
    shp_buf = io.BytesIO()
    dbf_buf = io.BytesIO()
    shx_buf = io.BytesIO()

    writer = shapefile.Writer(shp=shp_buf, dbf=dbf_buf, shx=shx_buf)
    writer.field("NAME", "C", size=40)
    writer.poly([SAMPLE_RING])
    writer.record("Talhão SHP")
    writer.close()

    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, "w") as zf:
        zf.writestr("talhao.shp", shp_buf.getvalue())
        zf.writestr("talhao.dbf", dbf_buf.getvalue())
        zf.writestr("talhao.shx", shx_buf.getvalue())

    parser = PlotParserFactory().get_parser("fazenda.zip")
    plots = parser.parse(zip_buf.getvalue())

    assert len(plots) == 1
    assert plots[0].name == "Talhão SHP"
    assert plots[0].area_ha > 100.0


def test_factory_rejects_unsupported_extension() -> None:
    with pytest.raises(UnsupportedPlotFormatError):
        PlotParserFactory().get_parser("talhoes.csv")


def test_parser_rejects_self_intersecting_polygon() -> None:
    bowtie = [
        [-60.15, -12.80],
        [-60.14, -12.79],
        [-60.14, -12.80],
        [-60.15, -12.79],
        [-60.15, -12.80],
    ]
    payload = json.dumps({"type": "Polygon", "coordinates": [bowtie]}).encode("utf-8")

    parser = PlotParserFactory().get_parser("invalido.geojson")
    with pytest.raises(InvalidPlotGeometryError):
        parser.parse(payload)
