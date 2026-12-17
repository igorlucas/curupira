import {
  ArrowRightIcon,
  DocumentTextIcon,
  ExclamationTriangleIcon,
  FireIcon,
  MapPinIcon,
  QuestionMarkCircleIcon,
  ShieldCheckIcon,
  Squares2X2Icon,
} from "@heroicons/react/24/outline";
import { useI18n } from "../../i18n/I18nContext";

interface HomePageProps {
  onEnter: () => void;
  onRequestAccess: () => void;
  onOpenHelp: () => void;
}

export function HomePage({ onEnter, onRequestAccess, onOpenHelp }: HomePageProps) {
  const { language, setLanguage, t, localize: l } = useI18n();

  const decisions = [
    {
      icon: Squares2X2Icon,
      title: l("Onde cresce menos", "Where growth is slowing"),
      body: l(
        "Queda de vigor por talhão, com a área afetada em hectares.",
        "Vigor decline by plot, with the affected area in hectares.",
      ),
    },
    {
      icon: FireIcon,
      title: l("Onde o fogo ameaça", "Where fire is a risk"),
      body: l(
        "Risco de incêndio consolidado para a propriedade.",
        "Fire risk summarized for the property.",
      ),
    },
    {
      icon: ExclamationTriangleIcon,
      title: l("Onde houve degradação", "Where cover was lost"),
      body: l(
        "Perda de biomassa e de cobertura vista no satélite.",
        "Biomass and canopy loss seen from satellite.",
      ),
    },
    {
      icon: MapPinIcon,
      title: l("O que inspecionar primeiro", "What to inspect first"),
      body: l(
        "Fila de inspeção em campo, com status por talhão.",
        "A field inspection queue, with status by plot.",
      ),
    },
  ];

  const steps = [
    {
      n: "01",
      title: l("Cadastre a área", "Register the area"),
      body: l(
        "Desenhe o perímetro no mapa ou importe talhões em GeoJSON, KML ou Shapefile. A área entra em hectares.",
        "Draw the boundary on the map or import plots as GeoJSON, KML, or Shapefile. Area is stored in hectares.",
      ),
    },
    {
      n: "02",
      title: l("Leia o satélite", "Read the satellite"),
      body: l(
        "Imagens Sentinel-2 / Copernicus, com máscara de nuvens e camada NDVI sobre os talhões.",
        "Sentinel-2 / Copernicus imagery, with cloud masking and an NDVI layer over the plots.",
      ),
    },
    {
      n: "03",
      title: l("Receba o alerta", "Get the alert"),
      body: l(
        "Queda de vigor e perda de biomassa abrem uma inspeção priorizada.",
        "A vigor drop or biomass loss opens a prioritized inspection.",
      ),
    },
    {
      n: "04",
      title: l("Exporte o PDF", "Export the PDF"),
      body: l(
        "Síntese executiva presa aos dados do talhão, pronta para compartilhar.",
        "An executive summary grounded in the plot data, ready to share.",
      ),
    },
  ];

  const audiences = [
    {
      title: l("Produtor e empresa florestal", "Forest producer or company"),
      body: l(
        "A situação da área em poucos indicadores e um PDF para a reunião de decisão.",
        "The area in a few indicators, plus a PDF for the decision meeting.",
      ),
    },
    {
      title: l("Gestão de campo", "Field management"),
      body: l(
        "O talhão que mudou e a ordem em que a equipe deve ir até ele.",
        "The plot that changed, and the order the crew should visit it.",
      ),
    },
    {
      title: l("Consultoria florestal", "Forestry consultancy"),
      body: l(
        "Uma conta acompanha várias propriedades, cada uma com perímetro, talhões e alertas.",
        "One account follows several properties, each with a boundary, plots, and alerts.",
      ),
    },
    {
      title: l("Sustentabilidade", "Sustainability"),
      body: l(
        "Evidência de vigor, degradação e risco de incêndio a partir de imagem pública.",
        "Evidence of vigor, degradation, and fire risk from public imagery.",
      ),
    },
  ];

  const faqs = [
    {
      q: l("Quem pode usar a plataforma?", "Who can use the platform?"),
      a: l(
        "Quem precisa desses resultados para acompanhar floresta: produtor e empresa florestal, gestão de campo, consultoria que acompanha várias propriedades e times de sustentabilidade. Cada conta vê as próprias áreas.",
        "Anyone who needs these results to follow a forest: a forest producer or company, field management, a consultancy watching several properties, and sustainability teams. Each account sees its own areas.",
      ),
    },
    {
      q: l("Para que servem os resultados?", "What are the results for?"),
      a: l(
        "Para decidir onde a floresta perde vigor, onde há risco de incêndio, onde houve degradação e qual talhão inspecionar primeiro. O painel, os alertas e o PDF reúnem essa leitura para a reunião e para a ida a campo. Não substituem inventário florestal nem um laudo oficial.",
        "To decide where the forest loses vigor, where fire risk is present, where cover was lost, and which plot to inspect first. The dashboard, the alerts, and the PDF gather that reading for a meeting and for the field visit. They do not replace a forest inventory or an official report.",
      ),
    },
    {
      q: l("De onde vem a imagem?", "Where does the imagery come from?"),
      a: l(
        "Do Sentinel-2, programa Copernicus. A leitura descarta cena com muita nuvem antes de calcular o NDVI.",
        "From Sentinel-2, in the Copernicus programme. Scenes with heavy cloud are set aside before NDVI is calculated.",
      ),
    },
    {
      q: l("Como entra o mapa da fazenda?", "How does the farm map get in?"),
      a: l(
        "Desenho do perímetro e dos talhões no mapa, ou importação em GeoJSON, KML e Shapefile, validada dentro do perímetro.",
        "By drawing the boundary and plots on the map, or by importing GeoJSON, KML, and Shapefile, checked against the boundary.",
      ),
    },
    {
      q: l("O que o PDF contém?", "What is in the PDF?"),
      a: l(
        "Resumo executivo, áreas críticas e recomendações calculadas só com os dados da propriedade. Sem dados pessoais no texto.",
        "An executive summary, critical areas, and recommendations computed only from the property data. No personal data in the text.",
      ),
    },
    {
      q: l("Quem vê os dados da conta?", "Who can see an account's data?"),
      a: l(
        "Somente o usuário autenticado. A conta pode exportar os próprios dados e pedir exclusão completa.",
        "Only the signed-in user. The account can export its own data and request full deletion.",
      ),
    },
  ];

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      <header className="border-b border-slate-800/80 px-6 py-4 sticky top-0 z-10 bg-slate-950/90 backdrop-blur">
        <div className="mx-auto max-w-6xl flex items-center justify-between gap-3">
          <span className="font-semibold tracking-tight text-white">{t("platformName")}</span>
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

      <main className="flex-1 px-6 py-14">
        <div className="mx-auto max-w-6xl w-full space-y-16">
          <section className="grid gap-10 lg:grid-cols-[1.15fr_0.85fr] items-center">
            <div className="space-y-5">
              <p className="text-sm font-medium text-emerald-400">{t("brandSubtitle")}</p>
              <h1 className="text-3xl sm:text-5xl font-bold tracking-tight text-white">
                {l(
                  "Veja onde a floresta perde vigor, onde o fogo ameaça e qual talhão inspecionar primeiro.",
                  "See where the forest loses vigor, where fire threatens, and which plot to inspect first.",
                )}
              </h1>
              <p className="text-sm sm:text-base text-slate-400 leading-relaxed max-w-xl">
                {l(
                  "Monitoramento de propriedades e talhões com Sentinel-2, alertas por talhão e um PDF executivo para a decisão.",
                  "Property and plot monitoring with Sentinel-2, alerts by plot, and an executive PDF for the decision.",
                )}
              </p>
              <div className="flex flex-wrap gap-3 pt-1">
                <button
                  type="button"
                  onClick={onEnter}
                  className="inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-6 py-3 text-sm font-semibold text-white hover:bg-emerald-500 transition-colors cursor-pointer"
                >
                  {l("Acessar Plataforma", "Access the Platform")}
                  <ArrowRightIcon className="h-4 w-4" aria-hidden="true" />
                </button>
                <a
                  href="#como-funciona"
                  className="inline-flex items-center rounded-xl border border-slate-700 px-6 py-3 text-sm font-medium text-slate-200 hover:border-emerald-500 transition-colors"
                >
                  {l("Ver como funciona", "See how it works")}
                </a>
              </div>
            </div>

            <aside
              aria-label={l("Painel de exemplo", "Example dashboard")}
              className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 space-y-4"
            >
              <div className="flex items-center justify-between gap-3">
                <p className="text-sm font-semibold text-white">
                  {l("Fazenda exemplo", "Example farm")}
                </p>
                <span className="rounded-full border border-emerald-500/40 bg-emerald-500/10 px-2 py-0.5 text-[10px] font-medium uppercase tracking-wide text-emerald-300">
                  {l("Exemplo", "Example")}
                </span>
              </div>
              <dl className="grid grid-cols-2 gap-3">
                {[
                  [l("Área monitorada", "Monitored area"), l("27.500 ha", "27,500 ha")],
                  [l("Risco de incêndio", "Fire risk"), l("Moderado", "Moderate")],
                  [l("Talhões críticos", "Critical plots"), "4"],
                  [l("Perda de vigor", "Vigor loss"), "380 ha"],
                ].map(([label, value]) => (
                  <div key={label} className="rounded-xl border border-slate-800 bg-slate-950/60 p-3">
                    <dt className="text-[11px] text-slate-500">{label}</dt>
                    <dd className="mt-1 text-sm font-semibold text-white">{value}</dd>
                  </div>
                ))}
              </dl>
              <p className="text-xs text-slate-500">
                {l(
                  "Ilustração do painel executivo. Os números não são de uma propriedade real.",
                  "Illustration of the executive dashboard. These figures are not from a real property.",
                )}
              </p>
            </aside>
          </section>

          <section className="space-y-4">
            <h2 className="text-lg font-semibold text-white">
              {l("Quatro respostas para quem decide", "Four answers for the person deciding")}
            </h2>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {decisions.map((item) => (
                <article key={item.title} className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5 space-y-2">
                  <h3 className="flex items-center gap-2 text-sm font-semibold text-white">
                    <item.icon className="h-4 w-4 text-emerald-400" aria-hidden="true" />
                    {item.title}
                  </h3>
                  <p className="text-xs text-slate-400 leading-relaxed">{item.body}</p>
                </article>
              ))}
            </div>
          </section>

          <section id="como-funciona" className="space-y-4 scroll-mt-24">
            <h2 className="text-lg font-semibold text-white">
              {l("Como a plataforma chega nessa resposta", "How the platform gets to that answer")}
            </h2>
            <ol className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {steps.map((step) => (
                <li key={step.n} className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5 space-y-2">
                  <p className="text-xs font-semibold text-emerald-400">{step.n}</p>
                  <h3 className="text-sm font-semibold text-white">{step.title}</h3>
                  <p className="text-xs text-slate-400 leading-relaxed">{step.body}</p>
                </li>
              ))}
            </ol>
          </section>

          <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {audiences.map((item) => (
              <article key={item.title} className="rounded-2xl border border-slate-800 p-5 space-y-2">
                <h2 className="text-sm font-semibold text-white">{item.title}</h2>
                <p className="text-xs text-slate-400 leading-relaxed">{item.body}</p>
              </article>
            ))}
          </section>

          <section className="grid gap-6 lg:grid-cols-[1fr_1fr] items-start">
            <div className="space-y-3">
              <h2 className="flex items-center gap-2 text-lg font-semibold text-white">
                <ShieldCheckIcon className="h-5 w-5 text-emerald-400" aria-hidden="true" />
                {l("O que sustenta a leitura", "What the reading rests on")}
              </h2>
              <ul className="space-y-2 text-sm text-slate-400">
                <li>{l("Imagem pública Sentinel-2 / Copernicus, sem sensor proprietário.", "Public Sentinel-2 / Copernicus imagery, with no proprietary sensor.")}</li>
                <li>{l("Cada conta vê só as próprias propriedades.", "Each account sees only its own properties.")}</li>
                <li>{l("Exportação dos dados do titular e exclusão completa da conta.", "Export of the account holder's data and full account deletion.")}</li>
                <li className="flex items-start gap-2">
                  <DocumentTextIcon className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" aria-hidden="true" />
                  <span>
                    {l(
                      "O relatório não inventa contexto fora dos indicadores do talhão.",
                      "The report does not invent context beyond the plot indicators.",
                    )}
                  </span>
                </li>
              </ul>
            </div>
            <div className="space-y-2">
              <h2 className="text-lg font-semibold text-white">{l("Perguntas frequentes", "Frequently asked questions")}</h2>
              {faqs.map((item) => (
                <details key={item.q} className="rounded-xl border border-slate-800 bg-slate-900/50 px-4 py-3">
                  <summary className="cursor-pointer text-sm font-medium text-white">{item.q}</summary>
                  <p className="pt-2 text-xs text-slate-400 leading-relaxed">{item.a}</p>
                </details>
              ))}
            </div>
          </section>

          <section className="rounded-2xl border border-emerald-500/30 bg-emerald-500/5 px-6 py-8 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <div className="space-y-1 max-w-xl">
              <h2 className="text-lg font-semibold text-white">
                {l("Acesse a plataforma e monitore a sua área", "Access the platform and monitor your area")}
              </h2>
              <p className="text-sm text-slate-400">
                {l(
                  "Envie a solicitação de uso. Depois da liberação, cadastre a propriedade e acompanhe os talhões.",
                  "Send an access request. After it is approved, register the property and follow the plots.",
                )}
              </p>
            </div>
            <button
              type="button"
              onClick={onRequestAccess}
              className="inline-flex items-center justify-center gap-2 rounded-xl bg-emerald-600 px-6 py-3 text-sm font-semibold text-white hover:bg-emerald-500 transition-colors cursor-pointer"
            >
              {l("Solicitar acesso", "Request access")}
              <ArrowRightIcon className="h-4 w-4" aria-hidden="true" />
            </button>
          </section>
        </div>
      </main>

      <footer className="border-t border-slate-800/80 px-6 py-4 text-center text-xs text-slate-500">
        <span>{t("platformName")}</span>
      </footer>
    </div>
  );
}
