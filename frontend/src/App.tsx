import { useCallback, useEffect, useState } from "react";
import { AuthPanel } from "./features/auth/AuthPanel";
import { PlotMapEditor } from "./features/map/PlotMapEditor";
import { PropertiesSidebar } from "./features/properties/PropertiesSidebar";
import { fetchApiHealth, listPlots, listProperties } from "./services/apiClient";
import type { HealthResponse, Plot, Property } from "./types/api";

const TOKEN_STORAGE_KEY = "curupira_access_token";

export function App() {
  const [token, setToken] = useState<string | null>(() =>
    localStorage.getItem(TOKEN_STORAGE_KEY),
  );
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [properties, setProperties] = useState<Property[]>([]);
  const [selectedPropertyId, setSelectedPropertyId] = useState<string | null>(null);
  const [plots, setPlots] = useState<Plot[]>([]);

  useEffect(() => {
    const controller = new AbortController();
    fetchApiHealth(controller.signal)
      .then(setHealth)
      .catch(() => setHealth(null));
    return () => controller.abort();
  }, []);

  const loadProperties = useCallback(async (authToken: string) => {
    const list = await listProperties(authToken);
    setProperties(list);
    setSelectedPropertyId((prev) => prev ?? list[0]?.id ?? null);
  }, []);

  const loadPlots = useCallback(
    async (authToken: string, propertyId: string, signal?: AbortSignal) => {
      const list = await listPlots(authToken, propertyId, signal);
      setPlots(list);
    },
    [],
  );

  useEffect(() => {
    if (!token) return;
    loadProperties(token).catch(() => {
      localStorage.removeItem(TOKEN_STORAGE_KEY);
      setToken(null);
    });
  }, [token, loadProperties]);

  useEffect(() => {
    if (!token || !selectedPropertyId) {
      setPlots([]);
      return;
    }
    const controller = new AbortController();
    loadPlots(token, selectedPropertyId, controller.signal).catch((err: unknown) => {
      if (err instanceof DOMException && err.name === "AbortError") return;
      setPlots([]);
    });
    return () => controller.abort();
  }, [token, selectedPropertyId, loadPlots]);

  function handleAuthenticated(newToken: string) {
    localStorage.setItem(TOKEN_STORAGE_KEY, newToken);
    setToken(newToken);
  }

  function handleLogout() {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    setToken(null);
    setProperties([]);
    setSelectedPropertyId(null);
    setPlots([]);
  }

  const selectedProperty =
    properties.find((prop) => prop.id === selectedPropertyId) ?? null;

  if (!token) {
    return (
      <main className="min-h-screen bg-slate-950 text-slate-100 flex flex-col items-center justify-center p-6 gap-4">
        <AuthPanel onAuthenticated={handleAuthenticated} />
        {health && (
          <p className="text-xs text-slate-500">
            API {health.status.toUpperCase()} • PostGIS{" "}
            {health.database.connected && health.database.postgis_enabled ? "Ativo" : "Inativo"}
          </p>
        )}
      </main>
    );
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      <header className="border-b border-slate-800 bg-slate-900/80 px-6 py-3 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <span className="text-lg font-bold text-white">Curupira</span>
          <span className="rounded-full bg-emerald-500/10 px-2.5 py-0.5 text-xs text-emerald-300 ring-1 ring-emerald-500/30">
            Editor de Talhões
          </span>
        </div>
        <div className="flex items-center gap-4 text-xs">
          {health && (
            <span className="text-slate-400">
              API: <strong className="text-emerald-400">{health.status.toUpperCase()}</strong>
            </span>
          )}
          <button
            type="button"
            onClick={handleLogout}
            className="rounded-lg border border-slate-700 px-3 py-1.5 text-slate-200 hover:border-rose-500 hover:text-rose-300 cursor-pointer"
          >
            Sair
          </button>
        </div>
      </header>

      <main className="flex-1 p-6 max-w-7xl w-full mx-auto flex flex-col lg:flex-row gap-6">
        <PropertiesSidebar
          token={token}
          properties={properties}
          selectedPropertyId={selectedPropertyId}
          onSelect={setSelectedPropertyId}
          onCreated={(created) => {
            setProperties((prev) => [created, ...prev]);
            setSelectedPropertyId(created.id);
          }}
        />

        {selectedProperty ? (
          <PlotMapEditor
            key={selectedProperty.id}
            token={token}
            property={selectedProperty}
            plots={plots}
            onPlotsUpdated={() => loadPlots(token, selectedProperty.id)}
          />
        ) : (
          <section className="flex-1 rounded-2xl border border-dashed border-slate-800 bg-slate-900/40 p-10 flex items-center justify-center text-sm text-slate-400">
            Cadastre ou selecione uma fazenda ao lado para desenhar ou importar talhões no mapa.
          </section>
        )}
      </main>
    </div>
  );
}

export default App;
