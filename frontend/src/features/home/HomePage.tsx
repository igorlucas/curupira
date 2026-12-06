import type { HealthResponse } from "../../types/api";

interface HomePageProps {
  health: HealthResponse | null;
  onEnter: () => void;
}

export function HomePage({ health, onEnter }: HomePageProps) {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      <header className="border-b border-slate-800/80 px-6 py-4">
        <div className="mx-auto max-w-6xl flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <span className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-500/15 border border-emerald-500/40 text-emerald-400 font-bold text-sm">
              C
            </span>
            <span className="font-semibold tracking-tight text-white">Curupira</span>
          </div>
          <button
            type="button"
            onClick={onEnter}
            className="rounded-lg bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-500 transition-colors cursor-pointer"
          >
            Entrar
          </button>
        </div>
      </header>

      <main className="flex-1 flex flex-col justify-center px-6 py-14">
        <div className="mx-auto max-w-5xl w-full space-y-12">
          <section className="text-center space-y-5 max-w-3xl mx-auto">
            <span className="inline-block rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3 py-1 text-[11px] font-medium text-emerald-300">
              Monitoramento Florestal Inteligente
            </span>
            <h1 className="text-3xl sm:text-5xl font-bold tracking-tight text-white">
              Gestão geoespacial de propriedades e talhões florestais
            </h1>
            <p className="text-sm sm:text-base text-slate-400 leading-relaxed">
              Cadastre propriedades rurais, delimite perímetros no mapa, importe talhões em
              GeoJSON, KML ou Shapefile e mantenha seus dados protegidos com conformidade LGPD.
            </p>
            <div className="pt-2 flex justify-center">
              <button
                type="button"
                onClick={onEnter}
                className="rounded-xl bg-emerald-600 px-6 py-3 text-sm font-semibold text-white hover:bg-emerald-500 transition-colors cursor-pointer"
              >
                Acessar Plataforma
              </button>
            </div>
          </section>

          <section className="grid gap-4 sm:grid-cols-3">
            <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5 space-y-2">
              <h2 className="text-sm font-semibold text-white">Propriedades & Perímetros</h2>
              <p className="text-xs text-slate-400 leading-relaxed">
                Desenhe o perímetro diretamente no mapa ou importe GeoJSON com cálculo automático da
                área em hectares.
              </p>
            </div>
            <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5 space-y-2">
              <h2 className="text-sm font-semibold text-white">Gestão de Talhões</h2>
              <p className="text-xs text-slate-400 leading-relaxed">
                Desenhe talhões manualmente ou importe em lote (GeoJSON, KML e Shapefile) com
                validação espacial dentro do perímetro.
              </p>
            </div>
            <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5 space-y-2">
              <h2 className="text-sm font-semibold text-white">Privacidade & LGPD</h2>
              <p className="text-xs text-slate-400 leading-relaxed">
                Isolamento estrito por usuário autenticado, exportação dos dados do titular e
                exclusão completa da conta.
              </p>
            </div>
          </section>
        </div>
      </main>

      <footer className="border-t border-slate-800/80 px-6 py-4 text-center text-xs text-slate-500">
        {health ? (
          <span>
            API {health.status.toUpperCase()} • PostGIS{" "}
            {health.database.connected && health.database.postgis_enabled ? "Ativo" : "Inativo"}
          </span>
        ) : (
          <span>Curupira — Plataforma de Monitoramento Florestal</span>
        )}
      </footer>
    </div>
  );
}
