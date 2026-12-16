import {
  ArrowRightIcon,
  ExclamationTriangleIcon,
  GlobeAltIcon,
  MapPinIcon,
  QuestionMarkCircleIcon,
  ShieldCheckIcon,
  Squares2X2Icon,
} from "@heroicons/react/24/outline";
import { useI18n } from "../../i18n/I18nContext";

interface HomePageProps {
  onEnter: () => void;
  onOpenHelp: () => void;
}

export function HomePage({ onEnter, onOpenHelp }: HomePageProps) {
  const { language, setLanguage, t, localize: l } = useI18n();
  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      <header className="border-b border-slate-800/80 px-6 py-4">
        <div className="mx-auto max-w-6xl flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <span className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-500/15 border border-emerald-500/40 text-emerald-400">
              <GlobeAltIcon className="h-5 w-5" aria-hidden="true" />
            </span>
            <span className="font-semibold tracking-tight text-white">{t("platformName")}</span>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              aria-label={l("Alterar idioma", "Change language")}
              onClick={() => setLanguage(language === "pt" ? "en" : "pt")}
              className="rounded-lg border border-slate-700 px-2.5 py-1.5 text-xs text-slate-200 hover:border-emerald-500"
            >
              {language === "pt" ? "PT | EN" : "EN | PT"}
            </button>
            <button
              type="button"
              onClick={onOpenHelp}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 px-3.5 py-2 text-xs font-medium text-slate-200 hover:border-emerald-500 transition-colors cursor-pointer"
            >
              <QuestionMarkCircleIcon className="h-4 w-4" aria-hidden="true" />
              {l("Ajuda", "Help")}
            </button>
            <button
              type="button"
              onClick={onEnter}
              className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-500 transition-colors cursor-pointer"
            >
              {l("Entrar", "Sign in")}
              <ArrowRightIcon className="h-3.5 w-3.5" aria-hidden="true" />
            </button>
          </div>
        </div>
      </header>

      <main className="flex-1 flex flex-col justify-center px-6 py-14">
        <div className="mx-auto max-w-5xl w-full space-y-12">
          <section className="text-center space-y-5 max-w-3xl mx-auto">
            <p className="inline-flex items-center justify-center gap-1.5 text-sm font-medium text-emerald-400">
              <GlobeAltIcon className="h-4 w-4" aria-hidden="true" />
              {t("brandSubtitle")}
            </p>
            <h1 className="text-3xl sm:text-5xl font-bold tracking-tight text-white">
              {l(
                "Gestão geoespacial de propriedades e talhões florestais",
                "Geospatial management of forest properties and plots",
              )}
            </h1>
            <p className="text-sm sm:text-base text-slate-400 leading-relaxed">
              {l(
                "Cadastre propriedades rurais, delimite perímetros no mapa e importe talhões em GeoJSON, KML ou Shapefile.",
                "Register properties, define boundaries on the map, and import plots using GeoJSON, KML, or Shapefile.",
              )}
            </p>
            <div className="pt-2 flex justify-center">
              <button
                type="button"
                onClick={onEnter}
                className="inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-6 py-3 text-sm font-semibold text-white hover:bg-emerald-500 transition-colors cursor-pointer"
              >
                {l("Acessar Plataforma", "Access the Platform")}
                <ArrowRightIcon className="h-4 w-4" aria-hidden="true" />
              </button>
            </div>
          </section>

          <section className="grid gap-4 sm:grid-cols-3">
            <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5 space-y-2">
              <h2 className="flex items-center gap-2 text-sm font-semibold text-white">
                <MapPinIcon className="h-4 w-4 text-emerald-400" aria-hidden="true" />
                {l("Propriedades & Perímetros", "Properties & Boundaries")}
              </h2>
              <p className="text-xs text-slate-400 leading-relaxed text-justify">
                {l(
                  "Desenhe o perímetro diretamente no mapa ou importe GeoJSON com cálculo automático da área em hectares.",
                  "Draw a boundary directly on the map or import GeoJSON; the area is calculated automatically in hectares.",
                )}
              </p>
            </div>
            <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5 space-y-2">
              <h2 className="flex items-center gap-2 text-sm font-semibold text-white">
                <Squares2X2Icon className="h-4 w-4 text-emerald-400" aria-hidden="true" />
                {l("Gestão de Talhões", "Plot Management")}
              </h2>
              <p className="text-xs text-slate-400 leading-relaxed text-justify">
                {l(
                  "Desenhe talhões manualmente ou importe em lote (GeoJSON, KML e Shapefile) com validação espacial dentro do perímetro.",
                  "Draw plots manually or import them in bulk (GeoJSON, KML, or Shapefile), with spatial validation against the property boundary.",
                )}
              </p>
            </div>
            <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5 space-y-2">
              <h2 className="flex items-center gap-2 text-sm font-semibold text-white">
                <GlobeAltIcon className="h-4 w-4 text-emerald-400" aria-hidden="true" />
                {l("Satélite & Painel", "Satellite Monitoring & Dashboard")}
              </h2>
              <p className="text-xs text-slate-400 leading-relaxed text-justify">
                {l(
                  "Monitoramento por satélite com máscara de nuvens, camadas NDVI no mapa, risco de incêndio e alertas automáticos de queda de vigor.",
                  "Satellite monitoring with cloud filtering, NDVI map layers, fire risk, and automatic vigor-drop alerts.",
                )}
              </p>
            </div>
            <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5 space-y-2">
              <h2 className="flex items-center gap-2 text-sm font-semibold text-white">
                <GlobeAltIcon className="h-4 w-4 text-emerald-400" aria-hidden="true" />
                {l("Relatórios PDF + IA", "PDF Reports + AI")}
              </h2>
              <p className="text-xs text-slate-400 leading-relaxed text-justify">
                {l(
                  "Síntese executiva baseada estritamente nos dados (sem PII), fallback determinístico e exportação em PDF pronta para compartilhamento.",
                  "An executive summary grounded strictly in data (no personal information), a deterministic fallback, and a shareable PDF export.",
                )}
              </p>
            </div>
            <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5 space-y-2">
              <h2 className="flex items-center gap-2 text-sm font-semibold text-white">
                <ExclamationTriangleIcon className="h-4 w-4 text-emerald-400" aria-hidden="true" />
                {l("Alertas & Inspeção Priorizada", "Alerts & Prioritized Inspections")}
              </h2>
              <p className="text-xs text-slate-400 leading-relaxed text-justify">
                {l(
                  "Detecção automática de queda de vigor e perda de biomassa por talhão, com fila de inspeção em campo e atualização de status.",
                  "Automatic detection of vigor decline and biomass loss by plot, with a prioritized field inspection queue and status updates.",
                )}
              </p>
            </div>
            <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5 space-y-2">
              <h2 className="flex items-center gap-2 text-sm font-semibold text-white">
                <ShieldCheckIcon className="h-4 w-4 text-emerald-400" aria-hidden="true" />
                {l("Privacidade", "Privacy")}
              </h2>
              <p className="text-xs text-slate-400 leading-relaxed text-justify">
                {l(
                  "Isolamento estrito por usuário autenticado, exportação dos dados do titular e exclusão completa da conta.",
                  "Strict separation by authenticated user, personal data export, and complete account deletion.",
                )}
              </p>
            </div>
          </section>
        </div>
      </main>

      <footer className="border-t border-slate-800/80 px-6 py-4 text-center text-xs text-slate-500">
        <span>{t("platformName")}</span>
      </footer>
    </div>
  );
}
