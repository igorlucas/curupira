export interface LatLngPoint {
  lat: number;
  lng: number;
}

const EARTH_RADIUS_M = 6378137;

/**
 * Calcula área aproximada em hectares usando fórmula geodésica esférica (Shoelace esférico).
 */
export function calculatePolygonAreaHa(points: LatLngPoint[]): number {
  if (points.length < 3) return 0;

  let area = 0;
  const len = points.length;
  for (let i = 0; i < len; i++) {
    const p1 = points[i];
    const p2 = points[(i + 1) % len];
    const lon1 = (p1.lng * Math.PI) / 180;
    const lat1 = (p1.lat * Math.PI) / 180;
    const lon2 = (p2.lng * Math.PI) / 180;
    const lat2 = (p2.lat * Math.PI) / 180;
    area += (lon2 - lon1) * (2 + Math.sin(lat1) + Math.sin(lat2));
  }
  const areaM2 = Math.abs((area * EARTH_RADIUS_M * EARTH_RADIUS_M) / 2);
  return Math.round((areaM2 / 10_000) * 100) / 100;
}

export function toClosedGeoJsonPolygon(points: LatLngPoint[]): {
  type: "Polygon";
  coordinates: number[][][];
} {
  const ring = points.map((p) => [p.lng, p.lat]);
  if (ring.length > 0) {
    ring.push([...ring[0]]);
  }
  return {
    type: "Polygon",
    coordinates: [ring],
  };
}
