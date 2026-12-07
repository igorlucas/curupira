import { useCallback, useEffect, useRef, useState } from "react";
import { AccountPanel } from "./features/account/AccountPanel";
import { AdminPanel } from "./features/admin/AdminPanel";
import { AuthPanel } from "./features/auth/AuthPanel";
import { HomePage } from "./features/home/HomePage";
import { PlotMapEditor } from "./features/map/PlotMapEditor";
import { PropertiesSidebar } from "./features/properties/PropertiesSidebar";
import {
  ApiError,
  fetchApiHealth,
  fetchMyProfile,
  listPlots,
  listProperties,
} from "./services/apiClient";
import type { HealthResponse, Plot, Property } from "./types/api";
import type { AreaUnit } from "./utils/geo";

const TOKEN_STORAGE_KEY = "curupira_access_token";

export function App() {
  const [token, setToken] = useState<string | null>(() =>
    localStorage.getItem(TOKEN_STORAGE_KEY),
  );
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [properties, setProperties] = useState<Property[]>([]);
  const [selectedPropertyId, setSelectedPropertyId] = useState<string | null>(null);
  const [plots, setPlots] = useState<Plot[]>([]);
  const [areaUnit, setAreaUnit] = useState<AreaUnit>("ha");
  const [activeView, setActiveView] = useState<"map" | "account" | "admin">("map");
  const [userRole, setUserRole] = useState<string>("user");
  const [showAuth, setShowAuth] = useState(false);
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
    setActiveView("map");
    setUserRole("user");
    setShowAuth(false);
  }, []);

  useEffect(() => {
    if (!token) return;
    let active = true;
    fetchMyProfile(token)
      .then((profile) => {
        if (active) setUserRole(profile.role ?? "user");
      })
      .catch(() => {
        // erro tratado pelas chamadas principais
      });
    return () => {
      active = false;
    };
  }, [token]);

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

  useEffect(() => {
    if (properties.length === 0) {
      if (selectedPropertyId !== null) setSelectedPropertyId(null);
      return;
    }
    if (!selectedPropertyId || !properties.some((p) => p.id === selectedPropertyId)) {
      setSelectedPropertyId(properties[0].id);
    }
  }, [properties, selectedPropertyId]);

  const selectedProperty =
    properties.find((prop) => prop.id === selectedPropertyId) ?? null;

  if (!token) {
    if (!showAuth) {
      return <HomePage health={health} onEnter={() => setShowAuth(true)} />;
    }
    return (
      <main className="min-h-screen bg-slate-950 text-slate-100 flex flex-col items-center justify-center p-6 gap-4">
        <div className="w-full max-w-md">
          <button
            type="button"
            onClick={() => setShowAuth(false)}
            className="mb-3 text-xs text-slate-400 hover:text-white cursor-pointer"
          >
            ← Voltar para início
          </button>
          <AuthPanel onAuthenticated={handleAuthenticated} />
        </div>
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
            Silvicultura Inteligente
          </span>
        </div>
        <div className="flex items-center gap-4 text-xs">
          <label className="flex items-center gap-1.5 text-slate-400">
            Unidade:
            <select
              aria-label="Unidade de área"
              value={areaUnit}
              onChange={(e) => setAreaUnit(e.target.value as AreaUnit)}
              className="rounded-md border border-slate-700 bg-slate-950 px-2 py-1 text-slate-200 focus:border-emerald-500 focus:outline-none"
            >
              <option value="ha">Hectares (ha)</option>
              <option value="km2">Quilômetros² (km²)</option>
              <option value="m2">Metros² (m²)</option>
            </select>
          </label>
          {health && (
            <span className="text-slate-400">
              API: <strong className="text-emerald-400">{health.status.toUpperCase()}</strong>
            </span>
          )}
          <button
            type="button"
            onClick={() => setActiveView((prev) => (prev === "account" ? "map" : "account"))}
            className="rounded-lg border border-slate-700 px-3 py-1.5 text-slate-200 hover:border-emerald-500 cursor-pointer"
          >
            {activeView === "account" ? "Voltar ao Mapa" : "Minha Conta"}
          </button>
          {userRole === "admin" && (
            <button
              type="button"
              onClick={() => setActiveView((prev) => (prev === "admin" ? "map" : "admin"))}
              className="rounded-lg border border-sky-500/40 bg-sky-500/10 px-3 py-1.5 text-xs font-medium text-sky-300 hover:bg-sky-500/20 cursor-pointer"
            >
              {activeView === "admin" ? "Voltar ao Mapa" : "Administração"}
            </button>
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
        {activeView === "account" ? (
          <AccountPanel
            token={token}
            onUnauthorized={handleLogout}
            onAccountDeleted={handleLogout}
          />
        ) : activeView === "admin" && userRole === "admin" ? (
          <AdminPanel token={token} onUnauthorized={handleLogout} />
        ) : (
          <>
            <PropertiesSidebar
              token={token}
              properties={properties}
              selectedPropertyId={selectedPropertyId}
              areaUnit={areaUnit}
              onSelect={setSelectedPropertyId}
              onUnauthorized={handleLogout}
              onCreated={(created, requestToken) => {
                if (tokenRef.current !== requestToken) return;
                setProperties((prev) => [created, ...prev]);
                setSelectedPropertyId(created.id);
              }}
              onUpdated={(updated, requestToken) => {
                if (tokenRef.current !== requestToken) return;
                setProperties((prev) => prev.map((p) => (p.id === updated.id ? updated : p)));
              }}
              onDeleted={(deletedId, requestToken) => {
                if (tokenRef.current !== requestToken) return;
                setProperties((prev) => prev.filter((p) => p.id !== deletedId));
                setSelectedPropertyId((currentId) => (currentId === deletedId ? null : currentId));
              }}
            />

            {selectedProperty ? (
              <PlotMapEditor
                key={selectedProperty.id}
                token={token}
                property={selectedProperty}
                plots={plots}
                areaUnit={areaUnit}
                onUnauthorized={handleLogout}
                onPropertyUpdated={(updated, requestToken) => {
                  if (tokenRef.current !== requestToken) return;
                  setProperties((prev) => prev.map((p) => (p.id === updated.id ? updated : p)));
                }}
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
          </>
        )}
      </main>
    </div>
  );
}

export default App;
