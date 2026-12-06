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
