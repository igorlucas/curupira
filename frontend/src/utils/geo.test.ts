import { calculatePolygonAreaHa, formatArea, toClosedGeoJsonPolygon } from "./geo";

describe("geo utils", () => {
  it("calcula área aproximada em hectares para polígono válido", () => {
    const square = [
      { lat: -12.8, lng: -60.15 },
      { lat: -12.8, lng: -60.14 },
      { lat: -12.79, lng: -60.14 },
      { lat: -12.79, lng: -60.15 },
    ];

    const areaHa = calculatePolygonAreaHa(square);
    expect(areaHa).toBeGreaterThan(100);
    expect(calculatePolygonAreaHa(square.slice(0, 2))).toBe(0);
  });

  it("fecha o anel GeoJSON automaticamente", () => {
    const points = [
      { lat: -12.8, lng: -60.15 },
      { lat: -12.8, lng: -60.14 },
      { lat: -12.79, lng: -60.14 },
    ];
    const geojson = toClosedGeoJsonPolygon(points);
    expect(geojson.type).toBe("Polygon");
    expect(geojson.coordinates[0]).toHaveLength(4);
    expect(geojson.coordinates[0][0]).toEqual(geojson.coordinates[0][3]);
  });

  it("formata área em ha, km² e m²", () => {
    expect(formatArea(100, "ha")).toContain("100 ha");
    expect(formatArea(100, "km2")).toContain("1 km²");
    expect(formatArea(1, "m2")).toContain("10.000 m²");
    expect(formatArea(1000, "ha", "en-US")).toContain("1,000 ha");
  });
});
