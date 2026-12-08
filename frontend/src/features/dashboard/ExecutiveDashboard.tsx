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

export function ExecutiveDashboard({
  token,
  propertyId,
  areaUnit,
  onUnauthorized,
}: ExecutiveDashboardProps) {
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
        setError(err instanceof Error ? err.message : "Erro ao carregar dashboard.");
      } finally {
        if (requestSeqRef.current === seq && propertyIdRef.current === targetPropertyId) {
          setLoading(false);
        }
      }
    },
    [propertyId, token, onUnauthorized],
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
      setError(err instanceof Error ? err.message : "Erro ao atualizar alerta.");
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
      setError(err instanceof Error ? err.message : "Erro ao gerar relatório PDF.");
    } finally {
      setDownloadingPdf(false);
    }
  }

  if (!propertyId) {
    return (
      <section className="flex-1 rounded-2xl border border-slate-800 bg-slate-900/90 p-6 flex items-center justify-center text-sm text-slate-400">
        Selecione uma propriedade na barra lateral para visualizar o Dashboard Executivo.
      </section>
    );
  }

  return (
    <section className="flex-1 rounded-2xl border border-slate-800 bg-slate-900/90 p-6 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 pb-4">
        <div>
          <h2 className="text-xl font-bold text-white">
            Dashboard Executivo {data ? `— ${data.property_name}` : ""}
          </h2>
          <div className="mt-1 space-y-0.5 text-xs text-slate-400">
            <p>
              {data?.last_valid_observation_at
                ? `Última leitura limpa: ${new Date(data.last_valid_observation_at).toLocaleDateString("pt-BR")}`
                : "Nenhuma leitura Sentinel-2 limpa registrada ainda."}
            </p>
            {data?.last_observation_at && (
              <p>
                Última passagem do satélite:{" "}
                {new Date(data.last_observation_at).toLocaleDateString("pt-BR")}
              </p>
            )}
            {data?.is_stale && (
              <p className="text-amber-400/90">Defasagem &gt; 20 dias (nuvens ou sem coleta)</p>
            )}
          </div>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => void handleDownloadPdf()}
            disabled={downloadingPdf || loading}
            title="Gerar e baixar Relatório Executivo em PDF"
            className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs transition-colors ${
              downloadingPdf
                ? "border-sky-500/50 bg-sky-500/10 text-sky-300 cursor-wait"
                : "border-slate-700 text-slate-200 hover:border-sky-500 cursor-pointer"
            }`}
          >
            <ArrowDownTrayIcon className="h-4 w-4" aria-hidden="true" />
            {downloadingPdf ? "Gerando PDF..." : "Gerar Relatório PDF"}
          </button>
          <button
            type="button"
            onClick={() => void loadDashboard(true)}
            disabled={loading}
            title="Sincronizar satélite e atualizar indicadores"
            aria-label="Atualizar indicadores"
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
            {loading ? "Atualizando..." : "Atualizar"}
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
                  As últimas {data.cloudy_observations_count} cenas Sentinel-2 encontradas
                  estavam cobertas por nuvens; aguardando próxima passagem limpa.
                </>
              ) : (
                <>
                  Ainda não há leituras Sentinel-2 para esta propriedade. Clique em{" "}
                  <strong>Atualizar</strong> para buscar os dados de satélite.
                </>
              )}
            </div>
          )}

          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
            <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-1">
              <p className="flex items-center gap-1.5 text-[11px] font-medium text-slate-400">
                <MapPinIcon className="h-4 w-4 text-emerald-400" aria-hidden="true" />
                Área Monitorada
              </p>
              <p className="text-xl font-bold text-white">
                {formatArea(data.monitored_area_ha, areaUnit)}
              </p>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-1">
              <p className="flex items-center gap-1.5 text-[11px] font-medium text-slate-400">
                <FireIcon className="h-4 w-4 text-amber-400" aria-hidden="true" />
                Risco de Incêndio
              </p>
              {data.last_valid_observation_at && data.biomass_variation_pct !== null ? (
                <span
                  className={`inline-block rounded-md border px-2 py-0.5 text-sm font-bold ${
                    RISK_STYLES[data.fire_risk_level] ?? RISK_STYLES.Baixo
                  }`}
                >
                  {data.fire_risk_level}
                </span>
              ) : (
                <>
                  <p className="text-xl font-bold text-slate-500">—</p>
                  <p className="text-[10px] text-slate-500">Aguardando coleta Sentinel-2</p>
                </>
              )}
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-1">
              <p className="flex items-center gap-1.5 text-[11px] font-medium text-slate-400">
                <ExclamationTriangleIcon className="h-4 w-4 text-rose-400" aria-hidden="true" />
                Talhões Críticos
              </p>
              {data.last_valid_observation_at && data.biomass_variation_pct !== null ? (
                <p className="text-xl font-bold text-white">{data.critical_plots_count}</p>
              ) : (
                <>
                  <p className="text-xl font-bold text-slate-500">—</p>
                  <p className="text-[10px] text-slate-500">Aguardando coleta Sentinel-2</p>
                </>
              )}
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-1">
              <p className="flex items-center gap-1.5 text-[11px] font-medium text-slate-400">
                <ChartBarIcon className="h-4 w-4 text-orange-400" aria-hidden="true" />
                Perda de Vigor
              </p>
              {data.last_valid_observation_at && data.biomass_variation_pct !== null ? (
                <p className="text-xl font-bold text-white">
                  {formatArea(data.vigor_loss_area_ha, areaUnit)}
                </p>
              ) : (
                <>
                  <p className="text-xl font-bold text-slate-500">—</p>
                  <p className="text-[10px] text-slate-500">Aguardando coleta Sentinel-2</p>
                </>
              )}
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-1">
              <p className="flex items-center gap-1.5 text-[11px] font-medium text-slate-400">
                <ArrowTrendingUpIcon className="h-4 w-4 text-sky-400" aria-hidden="true" />
                Biomassa (% mês)
              </p>
              {data.last_valid_observation_at && data.biomass_variation_pct !== null ? (
                <>
                  <p className="text-xl font-bold text-white">
                    {data.biomass_variation_pct >= 0 ? "+" : ""}
                    {data.biomass_variation_pct.toFixed(1)}%
                  </p>
                  <p className="text-[10px] text-slate-500">{data.biomass_note}</p>
                </>
              ) : (
                <>
                  <p className="text-xl font-bold text-slate-500">—</p>
                  <p className="text-[10px] text-slate-500">Aguardando coleta Sentinel-2</p>
                </>
              )}
            </div>
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-3">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Evolução Mensal (NDVI Médio)
              </h3>
              {data.monthly_evolution.length === 0 ? (
                <p className="text-xs text-slate-500">
                  Sem série mensal disponível até o momento.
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
                Alertas e Inspeção Priorizada
              </h3>
              {data.alerts.length === 0 ? (
                <p className="text-xs text-slate-500">
                  Nenhum alerta de queda de vigor registrado para esta propriedade.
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
                          {alert.severity}
                        </span>
                        <select
                          aria-label={`Status do alerta ${alert.id}`}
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
                          <option value="Novo">Novo</option>
                          <option value="Inspeção Agendada">Inspeção Agendada</option>
                          <option value="Resolvido">Resolvido</option>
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
                  Síntese Executiva
                </h3>
                <span className="rounded-full border border-slate-700 px-2 py-0.5 text-[10px] text-slate-400">
                  {summary.generated_by === "llm" ? "IA Grounded" : "Determinístico"}
                </span>
              </div>
              <div className="grid gap-3 md:grid-cols-3 text-xs">
                <div className="space-y-1">
                  <p className="font-semibold text-emerald-300">Resumo Executivo</p>
                  <p className="text-slate-300 leading-relaxed text-justify">
                    {summary.resumo_executivo}
                  </p>
                </div>
                <div className="space-y-1">
                  <p className="font-semibold text-amber-300">Áreas Críticas</p>
                  <p className="text-slate-300 leading-relaxed text-justify">
                    {summary.areas_criticas}
                  </p>
                </div>
                <div className="space-y-1">
                  <p className="font-semibold text-sky-300">Recomendações</p>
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
