import {
  ArrowRightIcon,
  GlobeAltIcon,
  MapPinIcon,
  ShieldCheckIcon,
  Squares2X2Icon,
} from "@heroicons/react/24/outline";
import type { HealthResponse } from "../../types/api";

interface HomePageProps {
  health: HealthResponse | null;
  onEnter: () => void;
}

type MilestoneStatus = "Em andamento" | "Concluído" | "Próximo" | "Planejado";

const MILESTONES: {
  id: string;
  title: string;
  description: string;
  status: MilestoneStatus;
}[] = [
  {
    id: "Marco 1",
    title: "Base & Cadastro Geoespacial",
    description:
      "Conta/privacidade, propriedades com perímetro, desenho e importação de talhões.",
    status: "Concluído",
  },
  {
    id: "Marco 2",
    title: "Satélite Sentinel-2",
    description: "Catálogo STAC Copernicus, recorte por talhão e máscara de nuvens.",
    status: "Concluído",
  },
  {
    id: "Marco 3",
    title: "Indicadores & Alertas",
    description: "NDVI/NDMI, risco de incêndio, alertas automáticos e dashboard.",
    status: "Concluído",
  },
  {
    id: "Marco 4",
    title: "Relatórios PDF + IA",
    description: "Resumos executivos auditáveis com grounding e exportação em PDF.",
    status: "Concluído",
  },
  {
    id: "Marco 5",
    title: "Piloto & Hardening",
    description: "Validação em área real de silvicultura, segurança e deploy em produção.",
    status: "Concluído",
  },
];

const STATUS_STYLES: Record<MilestoneStatus, { card: string; text: string }> = {
  "Em andamento": {
    card: "border-amber-500/40 bg-amber-500/10",
    text: "text-amber-300",
  },
  Concluído: {
    card: "border-emerald-500/40 bg-emerald-500/10",
    text: "text-emerald-300",
  },
  Próximo: {
    card: "border-slate-800 bg-slate-900/50",
    text: "text-sky-300",
  },
  Planejado: {
    card: "border-slate-800 bg-slate-900/50",
    text: "text-slate-400",
  },
};

export function HomePage({ health, onEnter }: HomePageProps) {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      <header className="border-b border-slate-800/80 px-6 py-4">
        <div className="mx-auto max-w-6xl flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <span className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-500/15 border border-emerald-500/40 text-emerald-400">
              <GlobeAltIcon className="h-5 w-5" aria-hidden="true" />
            </span>
            <span className="font-semibold tracking-tight text-white">Curupira</span>
          </div>
          <button
            type="button"
            onClick={onEnter}
            className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-500 transition-colors cursor-pointer"
          >
            Entrar
            <ArrowRightIcon className="h-3.5 w-3.5" aria-hidden="true" />
          </button>
        </div>
      </header>

      <main className="flex-1 flex flex-col justify-center px-6 py-14">
        <div className="mx-auto max-w-5xl w-full space-y-12">
          <section className="text-center space-y-5 max-w-3xl mx-auto">
            <p className="inline-flex items-center justify-center gap-1.5 text-sm font-medium text-emerald-400">
              <GlobeAltIcon className="h-4 w-4" aria-hidden="true" />
              Curupira - Silvicultura Inteligente
            </p>
            <h1 className="text-3xl sm:text-5xl font-bold tracking-tight text-white">
              Gestão geoespacial de propriedades e talhões florestais
            </h1>
            <p className="text-sm sm:text-base text-slate-400 leading-relaxed">
              Cadastre propriedades rurais, delimite perímetros no mapa e importe talhões em
              GeoJSON, KML ou Shapefile.
            </p>
            <div className="pt-2 flex justify-center">
              <button
                type="button"
                onClick={onEnter}
                className="inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-6 py-3 text-sm font-semibold text-white hover:bg-emerald-500 transition-colors cursor-pointer"
              >
                Acessar Plataforma
                <ArrowRightIcon className="h-4 w-4" aria-hidden="true" />
              </button>
            </div>
          </section>

          <section className="grid gap-4 sm:grid-cols-3">
            <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5 space-y-2">
              <h2 className="flex items-center gap-2 text-sm font-semibold text-white">
                <MapPinIcon className="h-4 w-4 text-emerald-400" aria-hidden="true" />
                Propriedades & Perímetros
              </h2>
              <p className="text-xs text-slate-400 leading-relaxed">
                Desenhe o perímetro diretamente no mapa ou importe GeoJSON com cálculo automático da
                área em hectares.
              </p>
            </div>
            <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5 space-y-2">
              <h2 className="flex items-center gap-2 text-sm font-semibold text-white">
                <Squares2X2Icon className="h-4 w-4 text-emerald-400" aria-hidden="true" />
                Gestão de Talhões
              </h2>
              <p className="text-xs text-slate-400 leading-relaxed">
                Desenhe talhões manualmente ou importe em lote (GeoJSON, KML e Shapefile) com
                validação espacial dentro do perímetro.
              </p>
            </div>
            <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5 space-y-2">
              <h2 className="flex items-center gap-2 text-sm font-semibold text-white">
                <GlobeAltIcon className="h-4 w-4 text-emerald-400" aria-hidden="true" />
                Satélite &amp; Dashboard
              </h2>
              <p className="text-xs text-slate-400 leading-relaxed">
                Monitoramento Sentinel-2 com máscara de nuvens, camadas NDVI no mapa, risco de
                incêndio e alertas automáticos de queda de vigor.
              </p>
            </div>
            <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5 space-y-2">
              <h2 className="flex items-center gap-2 text-sm font-semibold text-white">
                <GlobeAltIcon className="h-4 w-4 text-emerald-400" aria-hidden="true" />
                Relatórios PDF + IA
              </h2>
              <p className="text-xs text-slate-400 leading-relaxed">
                Síntese executiva com grounding estrito (sem PII), fallback determinístico e
                exportação em PDF pronta para compartilhamento.
              </p>
            </div>
            <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5 space-y-2">
              <h2 className="flex items-center gap-2 text-sm font-semibold text-white">
                <ShieldCheckIcon className="h-4 w-4 text-emerald-400" aria-hidden="true" />
                Privacidade
              </h2>
              <p className="text-xs text-slate-400 leading-relaxed">
                Isolamento estrito por usuário autenticado, exportação dos dados do titular e
                exclusão completa da conta.
              </p>
            </div>
          </section>

          <section className="space-y-4">
            <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
              Roadmap por Marcos
            </h2>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
              {MILESTONES.map((milestone) => {
                const style = STATUS_STYLES[milestone.status];
                return (
                  <div
                    key={milestone.id}
                    className={`rounded-xl border p-4 space-y-1.5 ${style.card}`}
                  >
                    <div
                      className={`flex items-center justify-between text-[11px] font-semibold ${style.text}`}
                    >
                      <span>{milestone.id}</span>
                      <span>{milestone.status}</span>
                    </div>
                    <p className="text-xs font-medium text-white">{milestone.title}</p>
                    <p className="text-[11px] text-slate-300 leading-relaxed">
                      {milestone.description}
                    </p>
                  </div>
                );
              })}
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
