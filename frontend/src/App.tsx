import { useEffect, useState } from "react";
import { fetchApiHealth } from "./services/healthService";
import type { HealthResponse } from "./types/health";

export function App() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    fetchApiHealth(controller.signal)
      .then((data) => {
        setHealth(data);
        setError(null);
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === "AbortError") {
          return;
        }
        setError(err instanceof Error ? err.message : "Erro ao conectar à API");
      });

    return () => controller.abort();
  }, []);

  return (
    <main className="min-h-screen bg-slate-950 text-slate-100 flex items-center justify-center p-6">
      <section className="max-w-2xl w-full rounded-2xl border border-emerald-800/60 bg-slate-900/90 p-8 shadow-xl">
        <span className="inline-flex items-center rounded-full bg-emerald-500/10 px-3 py-1 text-xs font-medium text-emerald-300 ring-1 ring-emerald-500/30">
          MVP Silvicultura • Sentinel-2 + IA
        </span>
        <h1 className="mt-4 text-3xl font-bold tracking-tight text-white">
          Projeto Curupira
        </h1>
        <p className="mt-2 text-slate-300">
          Plataforma open source de monitoramento florestal para detecção de queda de vigor,
          risco de incêndio e geração executiva de relatórios.
        </p>

        <div className="mt-6 rounded-xl border border-slate-800 bg-slate-950/70 p-4">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-400">
            Status da Infraestrutura
          </h2>
          {health ? (
            <dl className="mt-3 grid grid-cols-2 gap-3 text-sm">
              <div>
                <dt className="text-slate-400">API</dt>
                <dd className="font-semibold text-emerald-400">{health.status.toUpperCase()}</dd>
              </div>
              <div>
                <dt className="text-slate-400">PostgreSQL / PostGIS</dt>
                <dd className="font-semibold text-slate-100">
                  {health.database.connected && health.database.postgis_enabled
                    ? "Conectado (PostGIS ativo)"
                    : "Aguardando banco"}
                </dd>
              </div>
            </dl>
          ) : error ? (
            <p className="mt-2 text-sm text-amber-300">API offline no momento ({error})</p>
          ) : (
            <p className="mt-2 text-sm text-slate-400">Verificando conexão com a API...</p>
          )}
        </div>
      </section>
    </main>
  );
}

export default App;
