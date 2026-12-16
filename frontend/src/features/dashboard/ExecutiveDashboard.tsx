import {
  ArrowDownTrayIcon,
  ArrowPathIcon,
  ArrowTrendingUpIcon,
  ChartBarIcon,
  ExclamationTriangleIcon,
  FireIcon,
  MapPinIcon,
} from "@heroicons/react/24/outline";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  ApiError,
  downloadPropertyPdfReport,
  fetchPropertyDashboard,
  fetchPropertyExecutiveSummary,
  processPropertyAlerts,
  updateAlertStatus,
} from "../../services/apiClient";
import type {
  AlertItem,
  ExecutiveSummaryResponse,
  PropertyDashboardResponse,
} from "../../types/api";
import { type AreaUnit, formatArea } from "../../utils/geo";
import { useI18n } from "../../i18n/I18nContext";

interface ExecutiveDashboardProps {
  token: string;
  propertyId: string | null;
  areaUnit: AreaUnit;
  onUnauthorized: () => void;
}

const RISK_STYLES: Record<string, string> = {
  Baixo: "border-emerald-500/40 bg-emerald-500/10 text-emerald-300",
  Moderado: "border-amber-500/40 bg-amber-500/10 text-amber-300",
  Alto: "border-orange-500/40 bg-orange-500/10 text-orange-300",
  Crítico: "border-rose-500/40 bg-rose-500/10 text-rose-300",
};

function translateRisk(level: string, language: "pt" | "en"): string {
  if (language !== "en") return level;
  return {
    Baixo: "Low",
    Moderado: "Moderate",
    Alto: "High",
    Crítico: "Critical",
  }[level] ?? level;
}

function translateSeverity(severity: string, language: "pt" | "en"): string {
  if (language !== "en") return severity;
  return {
    BAIXA: "LOW",
    MODERADA: "MODERATE",
    ALTA: "HIGH",
    CRÍTICA: "CRITICAL",
  }[severity] ?? severity;
}

export function ExecutiveDashboard({
  token,
  propertyId,
  areaUnit,
  onUnauthorized,
}: ExecutiveDashboardProps) {
  const { language, t, localize: l } = useI18n();
  const [data, setData] = useState<PropertyDashboardResponse | null>(null);
  const [summary, setSummary] = useState<ExecutiveSummaryResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [downloadingPdf, setDownloadingPdf] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [updatingAlertId, setUpdatingAlertId] = useState<string | null>(null);
  const requestSeqRef = useRef(0);
  const propertyIdRef = useRef(propertyId);
  propertyIdRef.current = propertyId;

  const loadDashboard = useCallback(
    async (syncSatellite = false) => {
      const seq = ++requestSeqRef.current;
      const targetPropertyId = propertyId;
      if (!targetPropertyId) {
        setData(null);
        setSummary(null);
        setLoading(false);
        return;
      }
      setData((prev) => (prev?.property_id === targetPropertyId ? prev : null));
      setSummary(null);
      setLoading(true);
      setError(null);
      try {
        if (syncSatellite) {
          await processPropertyAlerts(token, targetPropertyId);
          if (requestSeqRef.current !== seq || propertyIdRef.current !== targetPropertyId) return;
        }
        const res = await fetchPropertyDashboard(token, targetPropertyId);
        if (requestSeqRef.current !== seq || propertyIdRef.current !== targetPropertyId) return;
        setData(res);
        void fetchPropertyExecutiveSummary(token, targetPropertyId)
          .then((summaryRes) => {
            if (requestSeqRef.current === seq && propertyIdRef.current === targetPropertyId) {
              setSummary(summaryRes);
            }
          })
          .catch(() => {
            if (requestSeqRef.current === seq && propertyIdRef.current === targetPropertyId) {
              setSummary(null);
            }
          });
      } catch (err: unknown) {
        if (requestSeqRef.current !== seq || propertyIdRef.current !== targetPropertyId) return;
        if (err instanceof ApiError && err.status === 401) {
          onUnauthorized();
          return;
        }
        setError(err instanceof Error ? err.message : l("Erro ao carregar dashboard.", "Failed to load dashboard."));
      } finally {
        if (requestSeqRef.current === seq && propertyIdRef.current === targetPropertyId) {
          setLoading(false);
        }
      }
    },
    [propertyId, token, onUnauthorized, language],
  );

  useEffect(() => {
    void loadDashboard();
  }, [loadDashboard]);

  async function handleStatusChange(
    alertId: string,
    nextStatus: AlertItem["status"],
  ) {
    const targetPropertyId = propertyId;
    setUpdatingAlertId(alertId);
    try {
      await updateAlertStatus(token, alertId, nextStatus);
      if (propertyIdRef.current !== targetPropertyId) return;
      await loadDashboard();
    } catch (err: unknown) {
      if (propertyIdRef.current !== targetPropertyId) return;
      if (err instanceof ApiError && err.status === 401) {
        onUnauthorized();
        return;
      }
      setError(err instanceof Error ? err.message : l("Erro ao atualizar alerta.", "Failed to update alert."));
    } finally {
      setUpdatingAlertId(null);
    }
  }

  async function handleDownloadPdf() {
    if (!propertyId) return;
    setDownloadingPdf(true);
    setError(null);
    try {
      await downloadPropertyPdfReport(token, propertyId);
    } catch (err: unknown) {
      if (err instanceof ApiError && err.status === 401) {
        onUnauthorized();
        return;
      }
      setError(err instanceof Error ? err.message : l("Erro ao gerar relatório PDF.", "Failed to generate PDF report."));
    } finally {
      setDownloadingPdf(false);
    }
  }

  if (!propertyId) {
    return (
      <section className="flex-1 rounded-2xl border border-slate-800 bg-slate-900/90 p-6 flex items-center justify-center text-sm text-slate-400">
        {t("selectProperty")}
      </section>
    );
  }

  return (
    <section className="flex-1 rounded-2xl border border-slate-800 bg-slate-900/90 p-6 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 pb-4">
        <div>
          <h2 className="text-xl font-bold text-white">
            {t("executiveDashboard")} {data ? `— ${data.property_name}` : ""}
          </h2>
          <div className="mt-1 space-y-0.5 text-xs text-slate-400">
            <p>
              {data?.last_valid_observation_at
                ? `${t("lastCleanReading")}: ${new Date(data.last_valid_observation_at).toLocaleDateString(language === "pt" ? "pt-BR" : "en-US")}`
                : t("noCleanReadingYet")}
            </p>
            {data?.last_observation_at && (
              <p>
                {t("lastSatellitePass")}:{" "}
                {new Date(data.last_observation_at).toLocaleDateString(language === "pt" ? "pt-BR" : "en-US")}
              </p>
            )}
            {data?.is_stale && (
              <p className="text-amber-400/90">{t("staleReading")}</p>
            )}
          </div>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => void handleDownloadPdf()}
            disabled={downloadingPdf || loading}
            title={l("Gerar e baixar Relatório Executivo em PDF", "Generate and download the Executive PDF Report")}
            className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs transition-colors ${
              downloadingPdf
                ? "border-sky-500/50 bg-sky-500/10 text-sky-300 cursor-wait"
                : "border-slate-700 text-slate-200 hover:border-sky-500 cursor-pointer"
            }`}
          >
            <ArrowDownTrayIcon className="h-4 w-4" aria-hidden="true" />
            {downloadingPdf ? t("generatingPdf") : t("generatePdf")}
          </button>
          <button
            type="button"
            onClick={() => void loadDashboard(true)}
            disabled={loading}
            title={l("Sincronizar satélite e atualizar indicadores", "Sync satellite data and refresh indicators")}
            aria-label={l("Atualizar indicadores", "Refresh indicators")}
            className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs transition-colors ${
              loading
                ? "border-emerald-500/50 bg-emerald-500/10 text-emerald-300 cursor-wait"
                : "border-slate-700 text-slate-200 hover:border-emerald-500 cursor-pointer"
            }`}
          >
            <ArrowPathIcon
              className={`h-4 w-4 ${loading ? "animate-spin" : ""}`}
              aria-hidden="true"
            />
            {loading ? t("refreshing") : t("refresh")}
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">
          {error}
        </div>
      )}

      {data && (
        <>
          {!data.last_valid_observation_at && (
            <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 px-4 py-3 text-xs text-amber-200">
              {data.cloudy_observations_count && data.cloudy_observations_count > 0 ? (
                <>
                  {t("cloudyScenes")} {data.cloudy_observations_count} {t("cloudyScenesEnd")}
                </>
              ) : (
                <>
                  {t("noSatelliteReading")} {language === "pt" ? "Clique em " : "Click "}
                  <strong>{t("refresh")}</strong>{" "}
                  {t("clickRefresh")}
                </>
              )}
            </div>
          )}

          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
            <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-1">
              <p className="flex items-center gap-1.5 text-[11px] font-medium text-slate-400">
                <MapPinIcon className="h-4 w-4 text-emerald-400" aria-hidden="true" />
                {t("monitoredArea")}
              </p>
              <p className="text-xl font-bold text-white">
                {formatArea(
                  data.monitored_area_ha,
                  areaUnit,
                  language === "pt" ? "pt-BR" : "en-US",
                )}
              </p>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-1">
              <p className="flex items-center gap-1.5 text-[11px] font-medium text-slate-400">
                <FireIcon className="h-4 w-4 text-amber-400" aria-hidden="true" />
                {t("fireRisk")}
              </p>
              {data.last_valid_observation_at && data.biomass_variation_pct !== null ? (
                <span
                  className={`inline-block rounded-md border px-2 py-0.5 text-sm font-bold ${
                    RISK_STYLES[data.fire_risk_level] ?? RISK_STYLES.Baixo
                  }`}
                >
                  {translateRisk(data.fire_risk_level, language)}
                </span>
              ) : (
                <>
                  <p className="text-xl font-bold text-slate-500">—</p>
                  <p className="text-[10px] text-slate-500">{t("waitingCollection")}</p>
                </>
              )}
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-1">
              <p className="flex items-center gap-1.5 text-[11px] font-medium text-slate-400">
                <ExclamationTriangleIcon className="h-4 w-4 text-rose-400" aria-hidden="true" />
                {t("criticalPlots")}
              </p>
              {data.last_valid_observation_at && data.biomass_variation_pct !== null ? (
                <p className="text-xl font-bold text-white">{data.critical_plots_count}</p>
              ) : (
                <>
                  <p className="text-xl font-bold text-slate-500">—</p>
                  <p className="text-[10px] text-slate-500">{t("waitingCollection")}</p>
                </>
              )}
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-1">
              <p className="flex items-center gap-1.5 text-[11px] font-medium text-slate-400">
                <ChartBarIcon className="h-4 w-4 text-orange-400" aria-hidden="true" />
                {t("vigorLoss")}
              </p>
              {data.last_valid_observation_at && data.biomass_variation_pct !== null ? (
                <p className="text-xl font-bold text-white">
                  {formatArea(
                    data.vigor_loss_area_ha,
                    areaUnit,
                    language === "pt" ? "pt-BR" : "en-US",
                  )}
                </p>
              ) : (
                <>
                  <p className="text-xl font-bold text-slate-500">—</p>
                  <p className="text-[10px] text-slate-500">{t("waitingCollection")}</p>
                </>
              )}
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-1">
              <p className="flex items-center gap-1.5 text-[11px] font-medium text-slate-400">
                <ArrowTrendingUpIcon className="h-4 w-4 text-sky-400" aria-hidden="true" />
                {t("biomass")}
              </p>
              {data.last_valid_observation_at && data.biomass_variation_pct !== null ? (
                <>
                  <p className="text-xl font-bold text-white">
                    {data.biomass_variation_pct >= 0 ? "+" : ""}
                    {data.biomass_variation_pct.toFixed(1)}%
                  </p>
                  <p className="text-[10px] text-slate-500">
                    {language === "en"
                      ? "Relative estimate based on satellite spectral variation"
                      : data.biomass_note}
                  </p>
                </>
              ) : (
                <>
                  <p className="text-xl font-bold text-slate-500">—</p>
                  <p className="text-[10px] text-slate-500">{t("waitingCollection")}</p>
                </>
              )}
            </div>
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-3">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                {t("monthlyEvolution")}
              </h3>
              {data.monthly_evolution.length === 0 ? (
                <p className="text-xs text-slate-500">
                  {t("noEvolution")}
                </p>
              ) : (
                <div className="space-y-2">
                  {data.monthly_evolution.map((pt) => (
                    <div key={pt.month} className="space-y-1 text-xs">
                      <div className="flex justify-between text-slate-300">
                        <span>{pt.month}</span>
                        <span>
                          NDVI {pt.ndvi_mean.toFixed(2)}
                          {pt.delta_pct !== null && (
                            <span
                              className={`ml-2 ${
                                pt.delta_pct >= 0 ? "text-emerald-400" : "text-rose-400"
                              }`}
                            >
                              ({pt.delta_pct >= 0 ? "+" : ""}
                              {pt.delta_pct.toFixed(1)}%)
                            </span>
                          )}
                        </span>
                      </div>
                      <div className="h-2 w-full rounded-full bg-slate-800 overflow-hidden">
                        <div
                          className="h-full rounded-full bg-emerald-500"
                          style={{ width: `${Math.max(0, Math.min(100, pt.ndvi_mean * 100))}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-3">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                {t("alertsInspection")}
              </h3>
              {data.alerts.length === 0 ? (
                <p className="text-xs text-slate-500">
                  {t("noAlert")}
                </p>
              ) : (
                <div className="space-y-2 max-h-64 overflow-y-auto">
                  {data.alerts.map((alert) => (
                    <div
                      key={alert.id}
                      className="rounded-lg border border-slate-800 bg-slate-900/80 p-3 text-xs space-y-2"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span
                          className={`rounded px-1.5 py-0.5 text-[10px] font-bold ${
                            alert.severity === "CRÍTICA"
                              ? "bg-rose-500/20 text-rose-300"
                              : "bg-amber-500/20 text-amber-300"
                          }`}
                        >
                          {translateSeverity(alert.severity, language)}
                        </span>
                        <select
                          aria-label={`${t("alertStatusLabel")} ${alert.id}`}
                          disabled={updatingAlertId === alert.id}
                          value={alert.status}
                          onChange={(e) =>
                            void handleStatusChange(
                              alert.id,
                              e.target.value as AlertItem["status"],
                            )
                          }
                          className="rounded border border-slate-700 bg-slate-950 px-2 py-0.5 text-[11px] text-slate-200"
                        >
                          <option value="Novo">{t("newAlert")}</option>
                          <option value="Inspeção Agendada">{t("scheduledAlert")}</option>
                          <option value="Resolvido">{t("resolvedAlert")}</option>
                        </select>
                      </div>
                      <p className="text-slate-200">{alert.message}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {summary && (
            <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-3">
              <div className="flex items-center justify-between gap-2">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                  {t("executiveSummary")}
                </h3>
                <span className="rounded-full border border-slate-700 px-2 py-0.5 text-[10px] text-slate-400">
                  {summary.generated_by === "llm" ? t("aiGrounded") : t("deterministic")}
                </span>
              </div>
              <div className="grid gap-3 md:grid-cols-3 text-xs">
                <div className="space-y-1">
                  <p className="font-semibold text-emerald-300">{t("executiveSummary")}</p>
                  <p className="text-slate-300 leading-relaxed text-justify">
                    {summary.resumo_executivo}
                  </p>
                </div>
                <div className="space-y-1">
                  <p className="font-semibold text-amber-300">{t("criticalAreas")}</p>
                  <p className="text-slate-300 leading-relaxed text-justify">
                    {summary.areas_criticas}
                  </p>
                </div>
                <div className="space-y-1">
                  <p className="font-semibold text-sky-300">{t("recommendations")}</p>
                  <p className="text-slate-300 leading-relaxed text-justify">
                    {summary.recomendacoes}
                  </p>
                </div>
              </div>
            </div>
          )}
        </>
      )}
    </section>
  );
}
