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
  role?: string;
  lgpd_consent_at: string;
}

export interface AdminAccessRequest {
  id: string;
  name: string;
  email: string;
  organization: string | null;
  phone: string | null;
  interest: string;
  status: string;
  created_at: string;
}

export interface AdminUser {
  id: string;
  name: string;
  email: string;
  role: string;
  created_at: string;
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


export interface AlertItem {
  id: string;
  property_id: string;
  plot_id: string;
  severity: "MODERADA" | "CRÍTICA";
  status: "Novo" | "Inspeção Agendada" | "Resolvido";
  drop_pct: number;
  days_window: number;
  message: string;
  created_at: string;
  updated_at: string;
}

export interface MonthlyEvolutionItem {
  month: string;
  ndvi_mean: number;
  delta_pct: number | null;
}

export interface PropertyDashboardResponse {
  property_id: string;
  property_name: string;
  monitored_area_ha: number;
  fire_risk_level: string;
  fire_risk_score: number | null;
  critical_plots_count: number;
  vigor_loss_area_ha: number;
  biomass_variation_pct: number | null;
  biomass_note: string;
  last_valid_observation_at: string | null;
  last_observation_at?: string | null;
  is_stale: boolean;
  cloudy_observations_count?: number;
  monthly_evolution: MonthlyEvolutionItem[];
  alerts: AlertItem[];
}

export interface ExecutiveSummaryResponse {
  property_id: string;
  resumo_executivo: string;
  areas_criticas: string;
  recomendacoes: string;
  generated_by: string;
}


export interface MapLayerPlotItem {
  plot_id: string;
  name: string;
  area_ha: number;
  geometry: GeoJSON.GeoJsonObject;
  latest_ndvi: number | null;
  latest_ndmi: number | null;
  fire_risk_level: string;
  is_critical: boolean;
  ndvi_color: string;
  last_valid_observation_at: string | null;
}

export interface MapLayersResponse {
  property_id: string;
  plots: MapLayerPlotItem[];
}
