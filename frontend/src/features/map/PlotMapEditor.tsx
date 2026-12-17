import {
  ArrowUturnLeftIcon,
  CheckIcon,
  PencilSquareIcon,
  TrashIcon,
} from "@heroicons/react/24/outline";
import L from "leaflet";
import { type ChangeEvent, useEffect, useMemo, useRef, useState } from "react";
import {
  ApiError,
  createDrawnPlot,
  deletePlot,
  fetchPropertyMapLayers,
  importPlotsFile,
  updatePlot,
  updateProperty,
} from "../../services/apiClient";
import type { MapLayerPlotItem, Plot, Property } from "../../types/api";
import {
  type AreaUnit,
  calculatePolygonAreaHa,
  formatArea,
  type LatLngPoint,
  toClosedGeoJsonPolygon,
} from "../../utils/geo";
import { useI18n } from "../../i18n/I18nContext";

interface PlotMapEditorProps {
  token: string;
  property: Property;
  plots: Plot[];
  areaUnit: AreaUnit;
  onPlotsUpdated: () => void;
  onPropertyUpdated: (prop: Property, requestToken: string) => void;
  onUnauthorized: () => void;
}

function translateRisk(level: string, language: "pt" | "en"): string {
  if (language === "pt") return level;
  return {
    Baixo: "Low",
    Moderado: "Moderate",
    Alto: "High",
    Crítico: "Critical",
    Indisponível: "Unavailable",
  }[level] ?? level;
}

function translatePlotWarning(warning: string, language: "pt" | "en"): string {
  if (language === "pt") return warning;
  if (warning === "Talhão fora ou parcialmente fora do perímetro da fazenda.") {
    return "A plot lies partly or entirely outside the property boundary.";
  }
  const areaWarning = warning.match(
    /^Soma dos talhões \((.+) ha\) excede a área declarada \((.+) ha\)\.$/,
  );
  if (areaWarning) {
    return `Total plot area (${areaWarning[1]} ha) exceeds the declared area (${areaWarning[2]} ha).`;
  }
  return `${warning} — untranslated import warning. Review the property boundary and plot area.`;
}

export function PlotMapEditor({
  token,
  property,
  plots,
  areaUnit,
  onPlotsUpdated,
  onPropertyUpdated,
  onUnauthorized,
}: PlotMapEditorProps) {
  const { language, localize: l } = useI18n();
  const mapContainerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const baseLayersRef = useRef<{ satellite: L.TileLayer; map: L.TileLayer } | null>(null);
  const baseLayersControlRef = useRef<L.Control.Layers | null>(null);
  const savedLayerRef = useRef<L.LayerGroup | null>(null);
  const draftLayerRef = useRef<L.LayerGroup | null>(null);
  const plotLayersRef = useRef<Map<string, L.GeoJSON>>(new Map());

  const [drawMode, setDrawMode] = useState<"none" | "plot" | "boundary">("none");
  const isDrawing = drawMode !== "none";
  const [draftPoints, setDraftPoints] = useState<LatLngPoint[]>([]);
  const [plotName, setPlotName] = useState("");
  const [editingPlotId, setEditingPlotId] = useState<string | null>(null);
  const [editingPlotName, setEditingPlotName] = useState("");
  const [confirmDeletePlotId, setConfirmDeletePlotId] = useState<string | null>(null);
  const [mapLayer, setMapLayer] = useState<"satellite" | "ndvi" | "critical">("satellite");
  const [layerMetricsByPlot, setLayerMetricsByPlot] = useState<Record<string, MapLayerPlotItem>>(
    {},
  );
  const [selectedPlotId, setSelectedPlotId] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [pendingSyncAreaHa, setPendingSyncAreaHa] = useState<number | null>(null);
  const [feedback, setFeedback] = useState<{ type: "ok" | "warn" | "err"; text: string } | null>(
    null,
  );

  const draftAreaHa = useMemo(() => calculatePolygonAreaHa(draftPoints), [draftPoints]);

  // Inicializa mapa Leaflet uma única vez
  useEffect(() => {
    if (!mapContainerRef.current || mapRef.current) return;

    const initialCenter: [number, number] =
      property.latitude != null && property.longitude != null
        ? [property.latitude, property.longitude]
        : [-12.795, -60.145];

    const map = L.map(mapContainerRef.current).setView(initialCenter, 13);

    const satellite = L.tileLayer(
      "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
      { attribution: "Esri World Imagery" },
    );
    const osm = L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "OpenStreetMap",
    });

    satellite.addTo(map);
    baseLayersRef.current = { satellite, map: osm };
    baseLayersControlRef.current = L.control.layers({
      Satellite: satellite,
      Map: osm,
    }).addTo(map);

    savedLayerRef.current = L.layerGroup().addTo(map);
    draftLayerRef.current = L.layerGroup().addTo(map);
    mapRef.current = map;

    return () => {
      map.remove();
      mapRef.current = null;
      baseLayersRef.current = null;
      baseLayersControlRef.current = null;
    };
  }, [property.latitude, property.longitude]);

  useEffect(() => {
    const map = mapRef.current;
    const baseLayers = baseLayersRef.current;
    if (!map || !baseLayers) return;
    baseLayersControlRef.current?.remove();
    baseLayersControlRef.current = L.control.layers({
      [language === "pt" ? "Satélite" : "Satellite"]: baseLayers.satellite,
      [language === "pt" ? "Mapa" : "Map"]: baseLayers.map,
    }).addTo(map);
  }, [language, property.latitude, property.longitude]);

  // Clique no mapa para adicionar vértices quando em modo desenho
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;

    const handleClick = (e: L.LeafletMouseEvent) => {
      if (!isDrawing) return;
      setDraftPoints((prev) => [...prev, { lat: e.latlng.lat, lng: e.latlng.lng }]);
    };

    map.on("click", handleClick);
    return () => {
      map.off("click", handleClick);
    };
  }, [isDrawing]);

  // Renderiza talhões salvos
  useEffect(() => {
    const layer = savedLayerRef.current;
    const map = mapRef.current;
    if (!layer || !map) return;

    layer.clearLayers();
    const bounds = L.latLngBounds([]);
    plotLayersRef.current.clear();

    if (property.boundary) {
      const boundaryLayer = L.geoJSON(property.boundary, {
        style: {
          color: "#38bdf8",
          weight: 2,
          dashArray: "8 6",
          fillColor: "#38bdf8",
          fillOpacity: 0.04,
        },
      });
      boundaryLayer.addTo(layer);
      bounds.extend(boundaryLayer.getBounds());
    }

    for (const plot of plots) {
      const popupEl = document.createElement("div");
      const titleEl = document.createElement("strong");
      titleEl.textContent = plot.name;
      popupEl.appendChild(titleEl);
      popupEl.appendChild(document.createElement("br"));
      popupEl.appendChild(
        document.createTextNode(
          `${l("Área", "Area")}: ${formatArea(
            plot.area_ha,
            areaUnit,
            language === "pt" ? "pt-BR" : "en-US",
          )}`,
        ),
      );
      popupEl.appendChild(document.createElement("br"));
      popupEl.appendChild(
        document.createTextNode(
          `${l("Origem", "Source")}: ${
            plot.input_source === "draw" ? l("Desenho", "Drawn") : l("Importação", "Import")
          }`,
        ),
      );

      const layerInfo = layerMetricsByPlot[plot.id];
      if (layerInfo) {
        popupEl.appendChild(document.createElement("br"));
        popupEl.appendChild(
          document.createTextNode(
            `NDVI: ${layerInfo.latest_ndvi !== null ? layerInfo.latest_ndvi.toFixed(2) : "—"} • ${l("Risco", "Risk")}: ${translateRisk(layerInfo.fire_risk_level, language)}`,
          ),
        );
        popupEl.appendChild(document.createElement("br"));
        popupEl.appendChild(
          document.createTextNode(
            `${l("Última imagem", "Last image")}: ${
              layerInfo.last_valid_observation_at
                ? new Date(layerInfo.last_valid_observation_at).toLocaleDateString(language === "pt" ? "pt-BR" : "en-US")
                : l("Sem leitura", "No reading")
            }`,
          ),
        );
      }

      let strokeColor = "#10b981";
      let fillColor = "#10b981";
      let fillOpacity = 0.25;
      if (mapLayer === "ndvi" && layerInfo) {
        strokeColor = layerInfo.ndvi_color;
        fillColor = layerInfo.ndvi_color;
        fillOpacity = 0.4;
      } else if (mapLayer === "critical" && layerInfo) {
        strokeColor = layerInfo.is_critical ? "#ef4444" : "#475569";
        fillColor = layerInfo.is_critical ? "#ef4444" : "#475569";
        fillOpacity = layerInfo.is_critical ? 0.45 : 0.15;
      }

      const geo = L.geoJSON(plot.geometry, {
        style: {
          color: strokeColor,
          weight: 2,
          fillColor,
          fillOpacity,
        },
      }).bindPopup(popupEl);
      geo.addTo(layer);
      plotLayersRef.current.set(plot.id, geo);
      bounds.extend(geo.getBounds());
    }
    if (bounds.isValid()) {
      map.fitBounds(bounds, { padding: [30, 30] });
    }
  }, [plots, property.boundary, areaUnit, mapLayer, layerMetricsByPlot]);

  useEffect(() => {
    let active = true;
    fetchPropertyMapLayers(token, property.id)
      .then((res) => {
        if (!active) return;
        const next: Record<string, MapLayerPlotItem> = {};
        for (const item of res.plots) {
          next[item.plot_id] = item;
        }
        setLayerMetricsByPlot(next);
      })
      .catch(() => {
        if (active) setLayerMetricsByPlot({});
      });
    return () => {
      active = false;
    };
  }, [token, property.id, plots]);

  // Renderiza rascunho de polígono desenhado
  useEffect(() => {
    const layer = draftLayerRef.current;
    if (!layer) return;
    layer.clearLayers();

    for (const pt of draftPoints) {
      L.circleMarker([pt.lat, pt.lng], {
        radius: 5,
        color: "#f59e0b",
        fillColor: "#fbbf24",
        fillOpacity: 1,
      }).addTo(layer);
    }

    if (draftPoints.length >= 2) {
      const latLngs = draftPoints.map((p) => [p.lat, p.lng] as [number, number]);
      if (draftPoints.length >= 3) {
        L.polygon(latLngs, {
          color: "#f59e0b",
          weight: 2,
          dashArray: "6 4",
          fillOpacity: 0.2,
        }).addTo(layer);
      } else {
        L.polyline(latLngs, { color: "#f59e0b", weight: 2, dashArray: "6 4" }).addTo(layer);
      }
    }
  }, [draftPoints]);

  async function handleSaveDrawn() {
    if (draftPoints.length < 3) return;
    if (!plotName.trim()) {
      setFeedback({
        type: "err",
        text: l("Informe o nome do talhão antes de salvar.", "Enter a plot name before saving."),
      });
      return;
    }
    setBusy(true);
    setFeedback(null);
    try {
      const saved = await createDrawnPlot(token, property.id, {
        name: plotName.trim(),
        geometry: toClosedGeoJsonPolygon(draftPoints),
      });
      setDraftPoints([]);
      setPlotName("");
      setDrawMode("none");
      if (saved.warnings && saved.warnings.length > 0) {
        const warnings = saved.warnings
          .map((warning) => translatePlotWarning(warning, language))
          .join(" ");
        setFeedback({
          type: "warn",
          text: l(
            `Talhão salvo com aviso: ${warnings}`,
            `Plot saved with a warning: ${warnings}`,
          ),
        });
      } else {
        setFeedback({
          type: "ok",
          text: l("Talhão desenhado salvo com sucesso.", "Plot drawn and saved successfully."),
        });
      }
      onPlotsUpdated();
    } catch (err: unknown) {
      if (err instanceof ApiError && err.status === 401) {
        onUnauthorized();
        return;
      }
      setFeedback({
        type: "err",
        text: err instanceof Error ? err.message : l("Erro ao salvar talhão.", "Failed to save plot."),
      });
    } finally {
      setBusy(false);
    }
  }

  async function handleSaveBoundary() {
    if (draftPoints.length < 3) return;
    setBusy(true);
    setFeedback(null);
    setPendingSyncAreaHa(null);
    const perimeterAreaHa = calculatePolygonAreaHa(draftPoints);
    const shouldAutoFill = property.total_area_ha === 0;
    try {
      const updated = await updateProperty(token, property.id, {
        boundary: toClosedGeoJsonPolygon(draftPoints),
        ...(shouldAutoFill ? { total_area_ha: perimeterAreaHa } : {}),
      });
      setDraftPoints([]);
      setDrawMode("none");
      if (shouldAutoFill) {
        setFeedback({
          type: "ok",
          text: l(
            `Perímetro salvo e área preenchida (${formatArea(perimeterAreaHa, areaUnit, language === "pt" ? "pt-BR" : "en-US")}).`,
            `Boundary saved and area filled in (${formatArea(perimeterAreaHa, areaUnit, language === "pt" ? "pt-BR" : "en-US")}).`,
          ),
        });
      } else if (Math.abs(perimeterAreaHa - property.total_area_ha) > 0.5) {
        setPendingSyncAreaHa(perimeterAreaHa);
        setFeedback({
          type: "warn",
          text: l(
            `Perímetro salvo (${formatArea(perimeterAreaHa, areaUnit, language === "pt" ? "pt-BR" : "en-US")}), diferente da área declarada (${formatArea(property.total_area_ha, areaUnit, language === "pt" ? "pt-BR" : "en-US")}).`,
            `Boundary saved (${formatArea(perimeterAreaHa, areaUnit, language === "pt" ? "pt-BR" : "en-US")}), which differs from the declared area (${formatArea(property.total_area_ha, areaUnit, language === "pt" ? "pt-BR" : "en-US")}).`,
          ),
        });
      } else {
        setFeedback({
          type: "ok",
          text: l("Perímetro da propriedade salvo com sucesso.", "Property boundary saved successfully."),
        });
      }
      onPropertyUpdated(updated, token);
      onPlotsUpdated();
    } catch (err: unknown) {
      if (err instanceof ApiError && err.status === 401) {
        onUnauthorized();
        return;
      }
      setFeedback({
        type: "err",
        text: err instanceof Error ? err.message : l("Erro ao salvar perímetro.", "Failed to save boundary."),
      });
    } finally {
      setBusy(false);
    }
  }

  async function handleSyncAreaToPerimeter() {
    if (pendingSyncAreaHa === null) return;
    setBusy(true);
    try {
      const updated = await updateProperty(token, property.id, {
        total_area_ha: pendingSyncAreaHa,
        boundary: property.boundary,
      });
      setPendingSyncAreaHa(null);
      setFeedback({
        type: "ok",
        text: l(
          `Área da propriedade atualizada para ${formatArea(updated.total_area_ha, areaUnit, language === "pt" ? "pt-BR" : "en-US")}.`,
          `Property area updated to ${formatArea(updated.total_area_ha, areaUnit, language === "pt" ? "pt-BR" : "en-US")}.`,
        ),
      });
      onPropertyUpdated(updated, token);
    } catch (err: unknown) {
      if (err instanceof ApiError && err.status === 401) {
        onUnauthorized();
        return;
      }
      setFeedback({
        type: "err",
        text: err instanceof Error ? err.message : l("Erro ao atualizar área.", "Failed to update area."),
      });
    } finally {
      setBusy(false);
    }
  }

  async function handleFileUpload(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setBusy(true);
    setFeedback(null);
    try {
      const imported = await importPlotsFile(token, property.id, file);
      const allWarnings = Array.from(new Set(imported.flatMap((p) => p.warnings ?? [])));
      if (allWarnings.length > 0) {
        const warnings = allWarnings
          .map((warning) => translatePlotWarning(warning, language))
          .join(" ");
        setFeedback({
          type: "warn",
          text: l(
            `${imported.length} talhão(ões) importado(s) com aviso: ${warnings}`,
            `${imported.length} plot(s) imported with a warning: ${warnings}`,
          ),
        });
      } else {
        setFeedback({
          type: "ok",
          text: l(
            `${imported.length} talhão(ões) importado(s) com sucesso.`,
            `${imported.length} plot(s) imported successfully.`,
          ),
        });
      }
      onPlotsUpdated();
    } catch (err: unknown) {
      if (err instanceof ApiError && err.status === 401) {
        onUnauthorized();
        return;
      }
      setFeedback({
        type: "err",
        text: err instanceof Error ? err.message : l("Erro ao importar arquivo.", "Failed to import file."),
      });
    } finally {
      e.target.value = "";
      setBusy(false);
    }
  }

  return (
    <section className="flex-1 rounded-2xl border border-slate-800 bg-slate-900/90 p-5 flex flex-col gap-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold text-white">{property.name}</h2>
          <p className="text-xs text-slate-400">
            {l("Talhões cadastrados:", "Registered plots:")} <strong>{plots.length}</strong>
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => {
              setDrawMode((prev) => (prev === "boundary" ? "none" : "boundary"));
              setDraftPoints([]);
              setFeedback(null);
            }}
            className={`rounded-lg px-3 py-2 text-xs font-semibold transition-colors cursor-pointer ${
              drawMode === "boundary"
                ? "bg-sky-500 text-slate-950"
                : "border border-slate-700 bg-slate-950 text-slate-200 hover:border-sky-500"
            }`}
          >
            {drawMode === "boundary"
              ? l("Cancelar Perímetro", "Cancel Boundary")
              : property.boundary
                ? l("Redesenhar Perímetro", "Redraw Boundary")
                : l("Desenhar Perímetro", "Draw Boundary")}
          </button>

          <button
            type="button"
            onClick={() => {
              setDrawMode((prev) => (prev === "plot" ? "none" : "plot"));
              setDraftPoints([]);
              setFeedback(null);
            }}
            className={`rounded-lg px-3 py-2 text-xs font-semibold transition-colors cursor-pointer ${
              drawMode === "plot"
                ? "bg-amber-500 text-slate-950"
                : "border border-slate-700 bg-slate-950 text-slate-200 hover:border-emerald-500"
            }`}
          >
            {drawMode === "plot"
              ? l("Cancelar Desenho", "Cancel Drawing")
              : l("Desenhar Talhão", "Draw Plot")}
          </button>

          <label className="rounded-lg bg-emerald-600 px-3 py-2 text-xs font-semibold text-white hover:bg-emerald-500 cursor-pointer">
            {l("Importar GeoJSON / KML / SHP", "Import GeoJSON / KML / SHP")}
            <input
              type="file"
              accept=".geojson,.json,.kml,.zip"
              onChange={handleFileUpload}
              disabled={busy}
              className="hidden"
            />
          </label>

          <div className="inline-flex rounded-lg border border-slate-700 bg-slate-950 p-0.5 text-xs">
            {(
              [
                ["satellite", l("Satélite", "Satellite")],
                ["ndvi", "NDVI"],
                ["critical", l("Áreas Críticas", "Critical Areas")],
              ] as const
            ).map(([key, label]) => (
              <button
                key={key}
                type="button"
                onClick={() => setMapLayer(key)}
                className={`rounded-md px-2.5 py-1.5 font-medium transition-colors cursor-pointer ${
                  mapLayer === key
                    ? "bg-emerald-600 text-white"
                    : "text-slate-300 hover:text-white"
                }`}
              >
                {label}
              </button>
            ))}
          </div>
        </div>
      </div>

      {mapLayer !== "satellite" && (
        <div className="flex flex-wrap items-center gap-3 text-[11px] text-slate-300 px-1">
          {mapLayer === "ndvi" ? (
            <>
              <span className="font-medium text-slate-400">{l("Legenda NDVI:", "NDVI Legend:")}</span>
              <span className="inline-flex items-center gap-1">
                <span className="h-2.5 w-2.5 rounded-sm bg-[#10b981]" />{" "}
                {l("Saudável (≥ 0,60)", "Healthy (≥ 0.60)")}
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="h-2.5 w-2.5 rounded-sm bg-[#f59e0b]" />{" "}
                {l("Moderado (0,40–0,59)", "Moderate (0.40–0.59)")}
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="h-2.5 w-2.5 rounded-sm bg-[#ef4444]" />{" "}
                {l("Baixo (< 0,40)", "Low (< 0.40)")}
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="h-2.5 w-2.5 rounded-sm bg-[#64748b]" />{" "}
                {l("Sem leitura", "No reading")}
              </span>
            </>
          ) : (
            <>
              <span className="font-medium text-slate-400">
                {l("Legenda Áreas Críticas:", "Critical Areas Legend:")}
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="h-2.5 w-2.5 rounded-sm bg-[#ef4444]" />{" "}
                {l("Crítico", "Critical")}
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="h-2.5 w-2.5 rounded-sm bg-[#475569]" />{" "}
                {l("Normal / Sem leitura", "Normal / No reading")}
              </span>
            </>
          )}
        </div>
      )}

      {isDrawing && (
        <div className="rounded-xl border border-amber-500/40 bg-amber-500/10 p-3 flex flex-wrap items-center gap-3 text-xs">
          <span className="text-amber-200">
            {l("Clique no mapa para marcar vértices", "Click the map to mark vertices")} (
            {draftPoints.length} {l("pontos", "points")} •{" "}
            <strong>
              {formatArea(draftAreaHa, areaUnit, language === "pt" ? "pt-BR" : "en-US")}
            </strong>{" "}
            {l("estimados", "estimated")})
            {drawMode === "boundary" && property.boundary
              ? l(" — substituirá o perímetro atual", " — this will replace the current boundary")
              : ""}
          </span>
          {drawMode === "plot" && (
            <input
              type="text"
              value={plotName}
              onChange={(e) => setPlotName(e.target.value)}
              placeholder={l("Nome do talhão (ex.: Talhão 7)", "Plot name (e.g. Plot 7)")}
              className="rounded-md border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white focus:border-amber-400 focus:outline-none"
            />
          )}
          <button
            type="button"
            onClick={() => setDraftPoints((prev) => prev.slice(0, -1))}
            disabled={draftPoints.length === 0}
            className="inline-flex items-center gap-1 rounded-md border border-slate-700 px-2.5 py-1.5 text-slate-200 disabled:opacity-40 cursor-pointer"
          >
            <ArrowUturnLeftIcon className="h-3.5 w-3.5" aria-hidden="true" />
            {l("Desfazer Ponto", "Undo Point")}
          </button>
          {drawMode === "plot" ? (
            <button
              type="button"
              onClick={handleSaveDrawn}
              disabled={busy || draftPoints.length < 3}
              className="inline-flex items-center gap-1 rounded-md bg-amber-500 px-3 py-1.5 font-semibold text-slate-950 disabled:opacity-40 cursor-pointer"
            >
              <CheckIcon className="h-3.5 w-3.5" aria-hidden="true" />
              {l("Salvar Talhão", "Save Plot")}
            </button>
          ) : (
            <button
              type="button"
              onClick={handleSaveBoundary}
              disabled={busy || draftPoints.length < 3}
              className="inline-flex items-center gap-1 rounded-md bg-sky-500 px-3 py-1.5 font-semibold text-slate-950 disabled:opacity-40 cursor-pointer"
            >
              <CheckIcon className="h-3.5 w-3.5" aria-hidden="true" />
              {l("Salvar Perímetro", "Save Boundary")}
            </button>
          )}
        </div>
      )}

      {feedback && (
        <div
          className={`rounded-lg border px-3 py-2 text-xs flex flex-wrap items-center justify-between gap-2 ${
            feedback.type === "ok"
              ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-300"
              : feedback.type === "warn"
                ? "border-amber-500/40 bg-amber-500/10 text-amber-200"
                : "border-rose-500/40 bg-rose-500/10 text-rose-300"
          }`}
        >
          <span>{feedback.text}</span>
          {pendingSyncAreaHa !== null && (
            <button
              type="button"
              onClick={handleSyncAreaToPerimeter}
              disabled={busy}
              className="rounded bg-amber-500 px-2.5 py-1 font-semibold text-slate-950 hover:bg-amber-400 cursor-pointer"
            >
              {l("Usar área do perímetro", "Use boundary area")}
            </button>
          )}
        </div>
      )}

      <div
        ref={mapContainerRef}
        className="h-[440px] w-full rounded-xl border border-slate-800 overflow-hidden z-0"
      />

      {plots.length > 0 && (
        <div className="space-y-2 pt-1">
          <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-400">
            {l("Talhões da propriedade", "Property Plots")}
          </h3>
          <ul className="divide-y divide-slate-800 rounded-xl border border-slate-800 bg-slate-950/60">
            {plots.map((plot) => (
              <li
                key={plot.id}
                className={`flex flex-wrap items-center justify-between gap-2 px-3 py-2 text-xs transition-colors ${
                  selectedPlotId === plot.id ? "bg-emerald-500/10" : ""
                }`}
              >
                {editingPlotId === plot.id ? (
                  <div className="flex flex-1 flex-wrap items-center gap-2">
                    <input
                      type="text"
                      value={editingPlotName}
                      onChange={(e) => setEditingPlotName(e.target.value)}
                      className="rounded border border-slate-700 bg-slate-900 px-2 py-1 text-white focus:border-emerald-500 focus:outline-none"
                    />
                    <button
                      type="button"
                      disabled={busy || !editingPlotName.trim()}
                      onClick={async () => {
                        setBusy(true);
                        setFeedback(null);
                        try {
                          await updatePlot(token, property.id, plot.id, {
                            name: editingPlotName.trim(),
                          });
                          setEditingPlotId(null);
                          setFeedback({
                            type: "ok",
                            text: l("Talhão atualizado com sucesso.", "Plot updated successfully."),
                          });
                          onPlotsUpdated();
                        } catch (err: unknown) {
                          if (err instanceof ApiError && err.status === 401) {
                            onUnauthorized();
                            return;
                          }
                          setFeedback({
                            type: "err",
                            text: err instanceof Error
                              ? err.message
                              : l("Erro ao atualizar talhão.", "Failed to update plot."),
                          });
                        } finally {
                          setBusy(false);
                        }
                      }}
                      className="rounded bg-emerald-600 px-2.5 py-1 font-semibold text-white hover:bg-emerald-500 disabled:opacity-40 cursor-pointer"
                    >
                      {l("Salvar", "Save")}
                    </button>
                    <button
                      type="button"
                      onClick={() => setEditingPlotId(null)}
                      className="rounded border border-slate-700 px-2.5 py-1 text-slate-300 hover:bg-slate-800 cursor-pointer"
                    >
                      {l("Cancelar", "Cancel")}
                    </button>
                  </div>
                ) : (
                  <>
                    <button
                      type="button"
                      onClick={() => {
                        setSelectedPlotId(plot.id);
                        const geo = plotLayersRef.current.get(plot.id);
                        if (geo) {
                          geo.openPopup();
                          mapRef.current?.panTo(geo.getBounds().getCenter());
                        }
                      }}
                      className="flex-1 text-left cursor-pointer hover:text-emerald-300 transition-colors"
                    >
                      <span className="font-medium text-white">{plot.name}</span>
                      <span className="ml-2 text-slate-400">
                        {formatArea(
                          plot.area_ha,
                          areaUnit,
                          language === "pt" ? "pt-BR" : "en-US",
                        )}
                      </span>
                    </button>
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        disabled={busy}
                        aria-label={`Editar ${plot.name}`}
                        title={l("Editar", "Edit")}
                        onClick={() => {
                          setConfirmDeletePlotId(null);
                          setEditingPlotId(plot.id);
                          setEditingPlotName(plot.name);
                        }}
                        className="rounded border border-slate-700 p-1.5 text-slate-300 hover:bg-slate-800 hover:text-white cursor-pointer"
                      >
                        <PencilSquareIcon className="h-3.5 w-3.5" aria-hidden="true" />
                      </button>
                      {confirmDeletePlotId === plot.id ? (
                        <>
                          <button
                            type="button"
                            disabled={busy}
                            onClick={async () => {
                              setBusy(true);
                              setFeedback(null);
                              try {
                                await deletePlot(token, property.id, plot.id);
                                setConfirmDeletePlotId(null);
                                setFeedback({ type: "ok", text: l("Talhão excluído.", "Plot deleted.") });
                                onPlotsUpdated();
                              } catch (err: unknown) {
                                if (err instanceof ApiError && err.status === 401) {
                                  onUnauthorized();
                                  return;
                                }
                                setFeedback({
                                  type: "err",
                                  text:
                                    err instanceof Error
                                      ? err.message
                                      : l("Erro ao excluir talhão.", "Failed to delete plot."),
                                });
                              } finally {
                                setBusy(false);
                              }
                            }}
                            className="rounded bg-rose-600 px-2 py-1 font-semibold text-white hover:bg-rose-500 cursor-pointer"
                          >
                            {l("Confirmar", "Confirm")}
                          </button>
                          <button
                            type="button"
                            onClick={() => setConfirmDeletePlotId(null)}
                            className="rounded border border-slate-700 px-2 py-1 text-slate-300 hover:bg-slate-800 cursor-pointer"
                          >
                            {l("Cancelar", "Cancel")}
                          </button>
                        </>
                      ) : (
                        <button
                          type="button"
                          disabled={busy}
                          aria-label={`Excluir ${plot.name}`}
                          title={l("Excluir", "Delete")}
                          onClick={() => {
                            setEditingPlotId(null);
                            setConfirmDeletePlotId(plot.id);
                          }}
                          className="rounded border border-rose-500/40 p-1.5 text-rose-300 hover:bg-rose-500/10 cursor-pointer"
                        >
                          <TrashIcon className="h-3.5 w-3.5" aria-hidden="true" />
                        </button>
                      )}
                    </div>
                  </>
                )}
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
