import type {
  AdminAccessRequest,
  AdminUser,
  ExecutiveSummaryResponse,
  HealthResponse,
  Plot,
  Property,
  TokenResponse,
  UserProfile,
} from "../types/api";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";
const LANGUAGE_STORAGE_KEY = "curupira_language";

function currentLanguage(): "pt" | "en" {
  const saved = localStorage.getItem(LANGUAGE_STORAGE_KEY);
  return saved === "en" ? "en" : "pt";
}

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function requestJson<T>(
  path: string,
  options: RequestInit = {},
  token?: string | null,
): Promise<T> {
  const headers = new Headers(options.headers);
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  headers.set("Accept-Language", currentLanguage());

  const response = await fetch(`${API_BASE_URL}${path}`, { ...options, headers });
  if (!response.ok) {
    let detail = `Erro ${response.status}`;
    try {
      const errBody = (await response.json()) as { detail?: string };
      if (errBody.detail) detail = errBody.detail;
    } catch {
      // ignora corpo não-JSON
    }
    throw new ApiError(detail, response.status);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

export function fetchApiHealth(signal?: AbortSignal): Promise<HealthResponse> {
  return requestJson<HealthResponse>("/api/v1/health", { signal });
}

export function registerUser(payload: {
  name: string;
  email: string;
  password: string;
  lgpd_consent: boolean;
}): Promise<{ id: string; email: string }> {
  return requestJson("/api/v1/auth/register", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function loginUser(payload: { email: string; password: string }): Promise<TokenResponse> {
  return requestJson("/api/v1/auth/login", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function submitAccessRequest(payload: {
  name: string;
  email: string;
  organization?: string;
  phone?: string;
  interest: string;
  lgpd_consent: boolean;
}): Promise<{ id: string; status: string }> {
  return requestJson("/api/v1/access-requests", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchMyProfile(token: string): Promise<UserProfile> {
  return requestJson("/api/v1/auth/me", {}, token);
}

export function updateMyProfile(token: string, name: string): Promise<UserProfile> {
  return requestJson(
    "/api/v1/auth/me",
    { method: "PATCH", body: JSON.stringify({ name }) },
    token,
  );
}

export function exportMyData(token: string): Promise<Record<string, unknown>> {
  return requestJson("/api/v1/privacy/export", {}, token);
}

export async function deleteMyAccount(token: string): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/api/v1/privacy/account`, {
    method: "DELETE",
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!response.ok) {
    throw new ApiError(`Erro ${response.status}`, response.status);
  }
}

export function listProperties(token: string): Promise<Property[]> {
  return requestJson("/api/v1/properties", {}, token);
}

export function createProperty(
  token: string,
  payload: {
    name: string;
    total_area_ha: number;
    latitude?: number;
    longitude?: number;
    boundary?: GeoJSON.GeoJsonObject | null;
  },
): Promise<Property> {
  return requestJson(
    "/api/v1/properties",
    { method: "POST", body: JSON.stringify(payload) },
    token,
  );
}

export function updateProperty(
  token: string,
  propertyId: string,
  payload: {
    name?: string;
    total_area_ha?: number;
    boundary?: GeoJSON.GeoJsonObject | null;
  },
): Promise<Property> {
  return requestJson(
    `/api/v1/properties/${propertyId}`,
    { method: "PATCH", body: JSON.stringify(payload) },
    token,
  );
}

export function deleteProperty(token: string, propertyId: string): Promise<void> {
  return requestJson(`/api/v1/properties/${propertyId}`, { method: "DELETE" }, token);
}

export function listPlots(
  token: string,
  propertyId: string,
  signal?: AbortSignal,
): Promise<Plot[]> {
  return requestJson(`/api/v1/properties/${propertyId}/plots`, { signal }, token);
}

export function fetchPropertyExecutiveSummary(
  token: string,
  propertyId: string,
): Promise<ExecutiveSummaryResponse> {
  const language = currentLanguage();
  return requestJson(
    `/api/v1/properties/${propertyId}/executive-summary?lang=${language}`,
    {},
    token,
  );
}

export async function downloadPropertyPdfReport(
  token: string,
  propertyId: string,
): Promise<void> {
  const language = currentLanguage();
  const response = await fetch(`${API_BASE_URL}/api/v1/properties/${propertyId}/reports/pdf?lang=${language}`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      "Accept-Language": language,
    },
  });
  if (!response.ok) {
    throw new ApiError("Falha ao gerar relatório PDF.", response.status);
  }
  const blob = await response.blob();
  const disposition = response.headers.get("Content-Disposition") ?? "";
  const match = disposition.match(/filename="([^"]+)"/);
  const filename = match?.[1] ?? "relatorio-curupira.pdf";
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function createDrawnPlot(
  token: string,
  propertyId: string,
  payload: { name: string; geometry: { type: "Polygon"; coordinates: number[][][] } },
): Promise<Plot> {
  return requestJson(
    `/api/v1/properties/${propertyId}/plots`,
    { method: "POST", body: JSON.stringify(payload) },
    token,
  );
}

export function importPlotsFile(token: string, propertyId: string, file: File): Promise<Plot[]> {
  const formData = new FormData();
  formData.append("file", file);
  return requestJson(
    `/api/v1/properties/${propertyId}/plots/import`,
    { method: "POST", body: formData },
    token,
  );
}

export function updatePlot(
  token: string,
  propertyId: string,
  plotId: string,
  payload: { name?: string; geometry?: { type: "Polygon"; coordinates: number[][][] } },
): Promise<Plot> {
  return requestJson(
    `/api/v1/properties/${propertyId}/plots/${plotId}`,
    { method: "PATCH", body: JSON.stringify(payload) },
    token,
  );
}

export function deletePlot(token: string, propertyId: string, plotId: string): Promise<void> {
  return requestJson(
    `/api/v1/properties/${propertyId}/plots/${plotId}`,
    { method: "DELETE" },
    token,
  );
}

export function listAdminAccessRequests(token: string): Promise<AdminAccessRequest[]> {
  return requestJson("/api/v1/admin/access-requests", {}, token);
}

export function approveAccessRequest(
  token: string,
  requestId: string,
  password: string,
): Promise<AdminUser> {
  return requestJson(
    `/api/v1/admin/access-requests/${requestId}/approve`,
    { method: "POST", body: JSON.stringify({ password }) },
    token,
  );
}

export function rejectAccessRequest(token: string, requestId: string): Promise<AdminAccessRequest> {
  return requestJson(
    `/api/v1/admin/access-requests/${requestId}/reject`,
    { method: "POST" },
    token,
  );
}

export function updateAdminAccessRequest(
  token: string,
  requestId: string,
  payload: { name?: string; organization?: string | null; phone?: string | null; interest?: string },
): Promise<AdminAccessRequest> {
  return requestJson(
    `/api/v1/admin/access-requests/${requestId}`,
    { method: "PATCH", body: JSON.stringify(payload) },
    token,
  );
}

export function deleteAdminAccessRequest(token: string, requestId: string): Promise<void> {
  return requestJson(`/api/v1/admin/access-requests/${requestId}`, { method: "DELETE" }, token);
}

export function listAdminUsers(token: string): Promise<AdminUser[]> {
  return requestJson("/api/v1/admin/users", {}, token);
}

export function createAdminUser(
  token: string,
  payload: {
    name: string;
    email: string;
    password: string;
    role: "admin" | "user";
    lgpd_consent: boolean;
  },
): Promise<AdminUser> {
  return requestJson(
    "/api/v1/admin/users",
    { method: "POST", body: JSON.stringify(payload) },
    token,
  );
}

export function updateAdminUser(
  token: string,
  userId: string,
  payload: { name?: string; email?: string; password?: string; role?: "admin" | "user" },
): Promise<AdminUser> {
  return requestJson(
    `/api/v1/admin/users/${userId}`,
    { method: "PATCH", body: JSON.stringify(payload) },
    token,
  );
}

export function deleteAdminUser(token: string, userId: string): Promise<void> {
  return requestJson(`/api/v1/admin/users/${userId}`, { method: "DELETE" }, token);
}


export function fetchPropertyDashboard(
  token: string,
  propertyId: string,
): Promise<import("../types/api").PropertyDashboardResponse> {
  const language = currentLanguage();
  return requestJson(
    `/api/v1/properties/${propertyId}/dashboard?lang=${language}`,
    {},
    token,
  );
}

export function updateAlertStatus(
  token: string,
  alertId: string,
  status: "Novo" | "Inspeção Agendada" | "Resolvido",
): Promise<import("../types/api").AlertItem> {
  return requestJson(
    `/api/v1/alerts/${alertId}`,
    { method: "PATCH", body: JSON.stringify({ status }) },
    token,
  );
}


export function fetchPropertyMapLayers(
  token: string,
  propertyId: string,
): Promise<import("../types/api").MapLayersResponse> {
  return requestJson(`/api/v1/properties/${propertyId}/map-layers`, {}, token);
}


export function processPropertyAlerts(
  token: string,
  propertyId: string,
): Promise<{ processed_scenes: number }> {
  return requestJson(
    `/api/v1/properties/${propertyId}/alerts/process`,
    { method: "POST" },
    token,
  );
}
