import { useCallback, useEffect, useRef, useState } from "react";
import { AuthPanel } from "./features/auth/AuthPanel";
import { PlotMapEditor } from "./features/map/PlotMapEditor";
import { PropertiesSidebar } from "./features/properties/PropertiesSidebar";
import { ApiError, fetchApiHealth, listPlots, listProperties } from "./services/apiClient";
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
  const tokenRef = useRef<string | null>(token);
  tokenRef.current = token;
  const selectedPropertyIdRef = useRef<string | null>(null);
  selectedPropertyIdRef.current = selectedPropertyId;
  const plotsRequestSeqRef = useRef(0);

  useEffect(() => {
    const controller = new AbortController();
    fetchApiHealth(controller.signal)
      .then(setHealth)
      .catch(() => setHealth(null));
    return () => controller.abort();
  }, []);

  const loadProperties = useCallback(async (authToken: string) => {
    const list = await listProperties(authToken);
    if (tokenRef.current !== authToken) return;
    setProperties((prev) => {
      const serverIds = new Set(list.map((p) => p.id));
      const localOnly = prev.filter((p) => !serverIds.has(p.id));
      return [...localOnly, ...list];
    });
    setSelectedPropertyId((prev) => prev ?? list[0]?.id ?? null);
  }, []);

  const loadPlots = useCallback(
    async (authToken: string, propertyId: string, signal?: AbortSignal) => {
      const reqId = ++plotsRequestSeqRef.current;
      const list = await listPlots(authToken, propertyId, signal);
      if (
        tokenRef.current === authToken &&
        selectedPropertyIdRef.current === propertyId &&
        plotsRequestSeqRef.current === reqId
      ) {
        setPlots(list);
      }
    },
    [],
  );

  const handleLogout = useCallback(() => {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    setToken(null);
    setProperties([]);
    setSelectedPropertyId(null);
    setPlots([]);
  }, []);

  useEffect(() => {
    if (!token) return;
    let active = true;
    loadProperties(token).catch((err: unknown) => {
      if (!active) return;
      if (err instanceof ApiError && err.status === 401) {
        handleLogout();
      }
    });
    return () => {
      active = false;
    };
  }, [token, loadProperties, handleLogout]);

  useEffect(() => {
    if (!token || !selectedPropertyId) {
      setPlots([]);
      return;
    }
    const controller = new AbortController();
    loadPlots(token, selectedPropertyId, controller.signal).catch((err: unknown) => {
      if (err instanceof DOMException && err.name === "AbortError") return;
      if (err instanceof ApiError && err.status === 401) {
        handleLogout();
        return;
      }
      setPlots([]);
    });
    return () => controller.abort();
  }, [token, selectedPropertyId, loadPlots, handleLogout]);

  function handleAuthenticated(newToken: string) {
    localStorage.setItem(TOKEN_STORAGE_KEY, newToken);
    setToken(newToken);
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
          onUnauthorized={handleLogout}
          onCreated={(created, requestToken) => {
            if (tokenRef.current !== requestToken) return;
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
            onUnauthorized={handleLogout}
            onPlotsUpdated={() => {
              loadPlots(token, selectedProperty.id).catch((err: unknown) => {
                if (err instanceof ApiError && err.status === 401) {
                  handleLogout();
                }
              });
            }}
          />
        ) : (
          <section className="flex-1 rounded-2xl border border-dashed border-slate-800 bg-slate-900/40 p-10 flex items-center justify-center text-sm text-slate-400">
            Cadastre ou selecione uma propriedade ao lado para desenhar ou importar talhões no
            mapa.
          </section>
        )}
      </main>
    </div>
  );
}

export default App;
