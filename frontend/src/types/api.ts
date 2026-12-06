export interface DatabaseHealth {
  connected: boolean;
  postgis_enabled: boolean;
  detail: string | null;
}

export interface HealthResponse {
  status: "ok" | "degraded" | "down";
  service: string;
  environment: string;
  database: DatabaseHealth;
  checked_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
}

export interface UserProfile {
  id: string;
  name: string;
  email: string;
  lgpd_consent_at: string;
}

export interface Property {
  id: string;
  name: string;
  total_area_ha: number;
  latitude: number | null;
  longitude: number | null;
  boundary?: GeoJSON.GeoJsonObject | null;
  created_at: string;
}

export interface Plot {
  id: string;
  property_id: string;
  name: string;
  geometry: GeoJSON.GeoJsonObject;
  area_ha: number;
  input_source: "import" | "draw";
  warnings?: string[];
  created_at: string;
}
