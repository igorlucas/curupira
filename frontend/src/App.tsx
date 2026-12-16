import {
  ArrowLeftIcon,
  ArrowRightStartOnRectangleIcon,
  ChartBarSquareIcon,
  GlobeAltIcon,
  MapIcon,
  QuestionMarkCircleIcon,
  ShieldCheckIcon,
  UserCircleIcon,
} from "@heroicons/react/24/outline";
import { useCallback, useEffect, useRef, useState } from "react";
import { AccountPanel } from "./features/account/AccountPanel";
import { AdminPanel } from "./features/admin/AdminPanel";
import { AuthPanel } from "./features/auth/AuthPanel";
import { ExecutiveDashboard } from "./features/dashboard/ExecutiveDashboard";
import { HomePage } from "./features/home/HomePage";
import { UserManualModal } from "./features/help/UserManualModal";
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
import { I18nProvider, useI18n } from "./i18n/I18nContext";

const TOKEN_STORAGE_KEY = "curupira_access_token";

function healthStatusLabel(status: HealthResponse["status"], language: "pt" | "en"): string {
  if (status === "ok") return "OK";
  if (language === "en") return status === "degraded" ? "DEGRADED" : "UNAVAILABLE";
  return status === "degraded" ? "DEGRADADO" : "INDISPONÍVEL";
}

function AppContent() {
  const { language, setLanguage, t, localize: l } = useI18n();
  const [token, setToken] = useState<string | null>(() =>
    localStorage.getItem(TOKEN_STORAGE_KEY),
  );
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [properties, setProperties] = useState<Property[]>([]);
  const [selectedPropertyId, setSelectedPropertyId] = useState<string | null>(null);
  const [plots, setPlots] = useState<Plot[]>([]);
  const [areaUnit, setAreaUnit] = useState<AreaUnit>("ha");
  const [activeView, setActiveView] = useState<"map" | "dashboard" | "account" | "admin">("map");
  const [userRole, setUserRole] = useState<string>("user");
  const [showAuth, setShowAuth] = useState(false);
  const [showHelp, setShowHelp] = useState(false);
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
      return (
        <>
          <HomePage
            onEnter={() => setShowAuth(true)}
            onOpenHelp={() => setShowHelp(true)}
          />
          {showHelp && <UserManualModal onClose={() => setShowHelp(false)} />}
        </>
      );
    }
    return (
      <main className="min-h-screen bg-slate-950 text-slate-100 flex flex-col items-center justify-center p-6 gap-4">
        <button
          type="button"
          aria-label={l("Alterar idioma", "Change language")}
          onClick={() => setLanguage(language === "pt" ? "en" : "pt")}
          className="absolute right-6 top-6 rounded-lg border border-slate-700 px-3 py-1.5 text-xs text-slate-200 hover:border-emerald-500"
        >
          {language === "pt" ? "PT | EN" : "EN | PT"}
        </button>
        <div className="w-full max-w-md">
          <button
            type="button"
            onClick={() => setShowAuth(false)}
            className="mb-3 inline-flex items-center gap-1.5 text-xs text-slate-400 hover:text-white cursor-pointer"
          >
            <ArrowLeftIcon className="h-3.5 w-3.5" aria-hidden="true" />
            {l("Voltar para início", "Back to home")}
          </button>
          <AuthPanel onAuthenticated={handleAuthenticated} />
        </div>
        {health && (
          <p className="text-xs text-slate-500">
            API {healthStatusLabel(health.status, language)} • PostGIS{" "}
            {health.database.connected && health.database.postgis_enabled
              ? l("Ativo", "Active")
              : l("Inativo", "Inactive")}
          </p>
        )}
      </main>
    );
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      <header className="border-b border-slate-800 bg-slate-900/80 px-6 py-3 flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <span className="inline-flex h-7 w-7 items-center justify-center rounded-lg bg-emerald-500/15 border border-emerald-500/40 text-emerald-400">
            <GlobeAltIcon className="h-4 w-4" aria-hidden="true" />
          </span>
          <span className="text-sm font-semibold text-white">
            {t("platformName")}
          </span>
        </div>
        <div className="flex items-center gap-4 text-xs">
          <button
            type="button"
            aria-label={l("Alterar idioma", "Change language")}
            onClick={() => setLanguage(language === "pt" ? "en" : "pt")}
            className="rounded-lg border border-slate-700 px-2 py-1 text-slate-200 hover:border-emerald-500"
          >
            {language === "pt" ? "PT" : "EN"} | {language === "pt" ? "EN" : "PT"}
          </button>
          <label className="flex items-center gap-1.5 text-slate-400">
            {l("Unidade:", "Units:")}
            <select
              aria-label={l("Unidade de área", "Area units")}
              value={areaUnit}
              onChange={(e) => setAreaUnit(e.target.value as AreaUnit)}
              className="rounded-md border border-slate-700 bg-slate-950 px-2 py-1 text-slate-200 focus:border-emerald-500 focus:outline-none"
            >
              <option value="ha">ha</option>
              <option value="km2">km²</option>
              <option value="m2">m²</option>
            </select>
          </label>
          {health && (
            <span className="text-slate-400">
              API: <strong className="text-emerald-400">{healthStatusLabel(health.status, language)}</strong>
            </span>
          )}
          <button
            type="button"
            onClick={() => setActiveView((prev) => (prev === "dashboard" ? "map" : "dashboard"))}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 px-3 py-1.5 text-slate-200 hover:border-emerald-500 cursor-pointer"
          >
            {activeView === "dashboard" ? (
              <>
                <MapIcon className="h-4 w-4" aria-hidden="true" />
                {l("Voltar ao Mapa", "Back to Map")}
              </>
            ) : (
              <>
                <ChartBarSquareIcon className="h-4 w-4" aria-hidden="true" />
                {l("Dashboard", "Dashboard")}
              </>
            )}
          </button>
          <button
            type="button"
            onClick={() => setActiveView((prev) => (prev === "account" ? "map" : "account"))}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 px-3 py-1.5 text-slate-200 hover:border-emerald-500 cursor-pointer"
          >
            {activeView === "account" ? (
              <>
                <MapIcon className="h-4 w-4" aria-hidden="true" />
                {l("Voltar ao Mapa", "Back to Map")}
              </>
            ) : (
              <>
                <UserCircleIcon className="h-4 w-4" aria-hidden="true" />
                {l("Minha Conta", "My Account")}
              </>
            )}
          </button>
          {userRole === "admin" && (
            <button
              type="button"
              onClick={() => setActiveView((prev) => (prev === "admin" ? "map" : "admin"))}
              className="inline-flex items-center gap-1.5 rounded-lg border border-sky-500/40 bg-sky-500/10 px-3 py-1.5 text-xs font-medium text-sky-300 hover:bg-sky-500/20 cursor-pointer"
            >
              {activeView === "admin" ? (
                <>
                  <MapIcon className="h-4 w-4" aria-hidden="true" />
                  {l("Voltar ao Mapa", "Back to Map")}
                </>
              ) : (
                <>
                  <ShieldCheckIcon className="h-4 w-4" aria-hidden="true" />
                  {l("Administração", "Administration")}
                </>
              )}
            </button>
          )}
          <button
            type="button"
            onClick={() => setShowHelp(true)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 px-3 py-1.5 text-slate-200 hover:border-emerald-500 cursor-pointer"
          >
            <QuestionMarkCircleIcon className="h-4 w-4" aria-hidden="true" />
            {l("Ajuda", "Help")}
          </button>
          <button
            type="button"
            onClick={handleLogout}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 px-3 py-1.5 text-slate-200 hover:border-rose-500 hover:text-rose-300 cursor-pointer"
          >
            <ArrowRightStartOnRectangleIcon className="h-4 w-4" aria-hidden="true" />
            {l("Sair", "Sign out")}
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
        ) : activeView === "dashboard" ? (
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
                setProperties((prev) =>
                  prev.map((prop) => (prop.id === updated.id ? updated : prop)),
                );
              }}
              onDeleted={(deletedId, requestToken) => {
                if (tokenRef.current !== requestToken) return;
                setProperties((prev) => {
                  const next = prev.filter((prop) => prop.id !== deletedId);
                  if (selectedPropertyIdRef.current === deletedId) {
                    setSelectedPropertyId(next[0]?.id ?? null);
                  }
                  return next;
                });
              }}
            />
            <ExecutiveDashboard
              token={token}
              propertyId={selectedPropertyId}
              areaUnit={areaUnit}
              onUnauthorized={handleLogout}
            />
          </>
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
                {l(
                  "Cadastre ou selecione uma propriedade ao lado para desenhar ou importar talhões no mapa.",
                  "Create or select a property to draw or import plots on the map.",
                )}
              </section>
            )}
          </>
        )}
      </main>
      {showHelp && <UserManualModal onClose={() => setShowHelp(false)} />}
    </div>
  );
}

export function App() {
  return (
    <I18nProvider>
      <AppContent />
    </I18nProvider>
  );
}

export default App;
