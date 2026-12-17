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

const API_ERROR_TRANSLATIONS: Record<string, string> = {
  "Token de autenticação não informado.": "Authentication token was not provided.",
  "Token inválido ou expirado.": "Authentication token is invalid or expired.",
  "Acesso restrito a administradores.": "Administrator access is required.",
  "Propriedade não encontrada.": "Property not found.",
  "Alerta não encontrado.": "Alert not found.",
  "Solicitação não encontrada.": "Request not found.",
  "Solicitação já foi processada.": "Request has already been processed.",
  "Solicitação sem registro de consentimento LGPD não pode ser aprovada.":
    "A request without recorded data-protection consent cannot be approved.",
  "Já existe um usuário cadastrado com este e-mail.": "A user with this email already exists.",
  "Usuário não encontrado.": "User not found.",
  "É obrigatório confirmar o consentimento LGPD do titular.":
    "The user's data-protection consent must be confirmed.",
  "Não é possível rebaixar o único administrador do sistema.":
    "The only system administrator cannot be demoted.",
  "Não é possível excluir a própria conta de administrador.":
    "You cannot delete your own administrator account.",
  "Não é possível excluir o único administrador do sistema.":
    "The only system administrator cannot be deleted.",
  "É obrigatório aceitar a Política de Privacidade (LGPD).":
    "You must accept the Privacy Policy (Brazilian General Data Protection Law).",
  "Já existe uma conta cadastrada para este e-mail. Faça login.":
    "An account with this email already exists. Please sign in.",
  "Já existe uma solicitação de acesso pendente para este e-mail.":
    "There is already a pending access request for this email.",
  "Arquivo excede o limite máximo de 10 MB.": "The file exceeds the 10 MB size limit.",
};

function httpErrorMessage(detail: string, status: number): string {
  if (currentLanguage() === "pt") return detail;
  const translated = API_ERROR_TRANSLATIONS[detail];
  if (translated) return translated;
  if (status === 401) return "Your session is invalid or has expired. Please sign in again.";
  if (status === 403) return "You are not allowed to perform this action.";
  if (status === 404) return "The requested resource was not found.";
  if (status === 409) return "This request conflicts with existing data.";
  if (status === 413) return "The uploaded file is too large.";
  if (status === 422) return "Please check the submitted data.";
  if (status >= 500) return "The server could not complete the request. Please try again later.";
  return `Request failed (HTTP ${status}).`;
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

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, { ...options, headers });
  } catch (error: unknown) {
    if (error instanceof DOMException && error.name === "AbortError") throw error;
    throw new ApiError(
      currentLanguage() === "pt"
        ? "Não foi possível conectar ao servidor. Verifique sua conexão e tente novamente."
        : "Could not connect to the server. Check your connection and try again.",
      0,
    );
  }
  if (!response.ok) {
    let detail =
      currentLanguage() === "pt"
        ? `Erro ${response.status}`
        : `Request failed (HTTP ${response.status}).`;
    try {
      const errBody = (await response.json()) as { detail?: string };
      if (errBody.detail) detail = errBody.detail;
    } catch {
      // ignora corpo não-JSON
    }
    throw new ApiError(httpErrorMessage(detail, response.status), response.status);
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
  let response: Response;
  try {
    response = await fetch(
      `${API_BASE_URL}/api/v1/properties/${propertyId}/reports/pdf?lang=${language}`,
      {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`,
          "Accept-Language": language,
        },
      },
    );
  } catch (error: unknown) {
    throw new ApiError(
      language === "pt"
        ? "Não foi possível conectar ao servidor. Verifique sua conexão e tente novamente."
        : "Could not connect to the server. Check your connection and try again.",
      0,
    );
  }
  if (!response.ok) {
    throw new ApiError(
      httpErrorMessage(
        language === "pt" ? "Falha ao gerar relatório PDF." : "Failed to generate PDF report.",
        response.status,
      ),
      response.status,
    );
  }
  const blob = await response.blob();
  const disposition = response.headers.get("Content-Disposition") ?? "";
  const match = disposition.match(/filename="([^"]+)"/);
  const filename =
    match?.[1] ??
    (language === "pt" ? "relatorio-monitoramento-florestal.pdf" : "forest-monitoring-report.pdf");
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
