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


def test_parsers_reject_malformed_inputs_without_raw_exceptions() -> None:
    factory = PlotParserFactory()

    # GeoJSON com feature não-objeto
    bad_geojson = json.dumps({"type": "FeatureCollection", "features": ["not-an-object"]}).encode()
    with pytest.raises(InvalidPlotGeometryError):
        factory.get_parser("bad.geojson").parse(bad_geojson)

    # KML com coordenada não numérica
    bad_kml = (
        b'<?xml version="1.0"?><kml><Placemark><name>X</name>'
        b"<Polygon><outerBoundaryIs><LinearRing><coordinates>abc,def,0</coordinates>"
        b"</LinearRing></outerBoundaryIs></Polygon></Placemark></kml>"
    )
    with pytest.raises(InvalidPlotGeometryError):
        factory.get_parser("bad.kml").parse(bad_kml)

    # Shapefile .zip com .shp corrompido
    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, "w") as zf:
        zf.writestr("corrupted.shp", b"not-a-valid-shp-binary")
    with pytest.raises(InvalidPlotGeometryError):
        factory.get_parser("bad.zip").parse(zip_buf.getvalue())


def test_plot_rejects_name_longer_than_180_chars() -> None:
    from uuid import uuid4

    from app.domain.plot import Plot

    with pytest.raises(InvalidPlotGeometryError):
        Plot(
            property_id=uuid4(),
            name="A" * 181,
            geometry_geojson={"type": "Polygon", "coordinates": [SAMPLE_RING]},
            area_ha=10.0,
            input_source="import",
        )


def test_kml_parser_preserves_inner_boundary_holes() -> None:
    outer_str = " ".join(f"{lon},{lat},0" for lon, lat in SAMPLE_RING)
    inner_ring = [
        [-60.148, -12.798],
        [-60.142, -12.798],
        [-60.142, -12.792],
        [-60.148, -12.792],
        [-60.148, -12.798],
    ]
    inner_str = " ".join(f"{lon},{lat},0" for lon, lat in inner_ring)
    kml = f"""<?xml version="1.0" encoding="UTF-8"?>
    <kml xmlns="http://www.opengis.net/kml/2.2">
      <Document>
        <Placemark>
          <name>Talhão com Clareira</name>
          <Polygon>
            <outerBoundaryIs><LinearRing><coordinates>{outer_str}</coordinates></LinearRing></outerBoundaryIs>
            <innerBoundaryIs><LinearRing><coordinates>{inner_str}</coordinates></LinearRing></innerBoundaryIs>
          </Polygon>
        </Placemark>
      </Document>
    </kml>""".encode()

    plots = PlotParserFactory().get_parser("clareira.kml").parse(kml)
    assert len(plots) == 1
    assert len(plots[0].geometry_geojson["coordinates"]) == 2


def test_kml_parser_rejects_linestring_without_polygon() -> None:
    kml = (
        b"<kml><Placemark><name>Linha</name><LineString><coordinates>"
        b"-60.15,-12.80,0 -60.14,-12.80,0 -60.14,-12.79,0"
        b"</coordinates></LineString></Placemark></kml>"
    )
    with pytest.raises(InvalidPlotGeometryError):
        PlotParserFactory().get_parser("line.kml").parse(kml)


def test_parser_rejects_open_ring_and_antimeridian_crossing() -> None:
    factory = PlotParserFactory()

    open_ring = json.dumps(
        {
            "type": "Polygon",
            "coordinates": [
                [[-60.15, -12.80], [-60.14, -12.80], [-60.14, -12.79], [-60.15, -12.79]]
            ],
        }
    ).encode()
    with pytest.raises(InvalidPlotGeometryError):
        factory.get_parser("open.geojson").parse(open_ring)

    antimeridian = json.dumps(
        {
            "type": "Polygon",
            "coordinates": [
                [[179.0, -1.0], [-179.0, -1.0], [-179.0, -0.5], [179.0, -0.5], [179.0, -1.0]]
            ],
        }
    ).encode()
    with pytest.raises(InvalidPlotGeometryError):
        factory.get_parser("anti.geojson").parse(antimeridian)

    non_numeric = json.dumps(
        {"type": "Polygon", "coordinates": [[["bad", "bad"], [1, 0], [1, 1], ["bad", "bad"]]]}
    ).encode()
    with pytest.raises(InvalidPlotGeometryError):
        factory.get_parser("non_num.geojson").parse(non_numeric)
