import { BookOpenIcon, XMarkIcon } from "@heroicons/react/24/outline";
import { useEffect, useRef } from "react";
import { useI18n } from "../../i18n/I18nContext";

interface UserManualModalProps {
  onClose: () => void;
}

const MANUAL_SECTIONS: { title: [string, string]; body: [string, string] }[] = [
  {
    title: ["1. Para que serve", "1. What it is for"],
    body: [
      "A plataforma mostra onde a floresta perde vigor, onde há risco de incêndio, onde houve degradação e qual talhão inspecionar primeiro. O painel, os alertas e o PDF servem à decisão e à ida a campo. Produtor, gestão de campo, consultoria e sustentabilidade usam a própria conta. Uma conta pode acompanhar várias propriedades.",
      "The platform shows where the forest loses vigor, where fire risk is present, where cover was lost, and which plot to inspect first. The dashboard, the alerts, and the PDF support the decision and the field visit. A producer, field management, a consultancy, and a sustainability team each use their own account. One account can follow several properties.",
    ],
  },
  {
    title: ["2. Como obter acesso", "2. How to get access"],
    body: [
      "Na página inicial, use Solicitar acesso e informe nome, e-mail, interesse de uso e o consentimento da privacidade. Empresa e telefone são opcionais. O administrador analisa o pedido e libera as credenciais. Quem já tem conta usa Entrar. Sem essa liberação, o cadastro de propriedades não abre.",
      "On the home page, use Request access and provide your name, email, intended use, and privacy consent. Organization and phone are optional. An administrator reviews the request and issues credentials. If you already have an account, use Sign in. Property registration stays closed until access is granted.",
    ],
  },
  {
    title: ["3. Propriedades e Perímetros", "3. Properties and Boundaries"],
    body: [
      "Na barra lateral, cadastre uma nova propriedade informando o nome e desenhando o perímetro no mapa ou importando um arquivo GeoJSON. Quando a propriedade possui perímetro vinculado, a área total em hectares é calculada automaticamente.",
      "In the sidebar, create a property by entering its name and drawing its boundary on the map or importing a GeoJSON file. When a boundary is set, the total area in hectares is calculated automatically.",
    ],
  },
  {
    title: ["4. Gestão de Talhões", "4. Plot Management"],
    body: [
      "Selecione uma propriedade para desenhar talhões no mapa ou importar em lote (GeoJSON, KML ou Shapefile). Na criação e na importação, o talhão é conferido contra o perímetro. Redesenhar o perímetro depois não remove os talhões que ficaram de fora.",
      "Select a property to draw plots on the map or import them in bulk (GeoJSON, KML, or Shapefile). On create and import, each plot is checked against the boundary. Redrawing the boundary later does not remove plots left outside it.",
    ],
  },
  {
    title: ["5. Monitoramento por Satélite e Cobertura de Nuvens", "5. Satellite Monitoring and Cloud Coverage"],
    body: [
      "Clique em Atualizar no Painel Executivo para consultar imagens de satélite. O sistema aplica máscara de nuvens e busca primeiro nos últimos 30 dias (expandindo para 90 dias se ainda não houver leitura limpa). Se todas as cenas recentes estiverem nubladas, o painel informa a última passagem do satélite e aguarda uma coleta limpa.",
      "Select Refresh on the Executive Dashboard to retrieve satellite imagery. The system filters out cloud-covered imagery and first searches the last 30 days (expanding to 90 days if no clear reading is available). If all recent scenes are cloudy, the dashboard shows the latest pass and waits for a clear observation.",
    ],
  },
  {
    title: ["6. Indicadores do Dashboard", "6. Dashboard Indicators"],
    body: [
      "A Área Monitorada soma os talhões cadastrados; o Risco de Incêndio (Baixo, Moderado, Alto ou Crítico) combina umidade espectral (NDMI) e quedas recentes; Talhões Críticos e Perda de Vigor destacam áreas com queda relevante de NDVI; e Biomassa (% mês) estima a variação relativa mensal entre leituras limpas.",
      "Monitored Area is the sum of registered plots. Fire Risk (Low, Moderate, High, or Critical) combines spectral moisture (NDMI) and recent drops. Critical Plots and Vigor Loss highlight areas with significant NDVI decline, while Biomass (% month) estimates relative monthly change between clear readings.",
    ],
  },
  {
    title: ["7. Alertas e Inspeção Priorizada", "7. Alerts and Prioritized Inspections"],
    body: [
      "Quando qualquer talhão sofre queda acentuada de NDVI entre leituras limpas, um alerta é gerado automaticamente. Acompanhe e atualize o status de campo entre Novo, Inspeção Agendada e Resolvido.",
      "An alert is generated automatically when a plot has a significant NDVI drop between clear readings. Track alerts and update their status to New, Inspection Scheduled, or Resolved.",
    ],
  },
  {
    title: ["8. Síntese Executiva e Relatório PDF", "8. Executive Summary and PDF Report"],
    body: [
      "A Síntese Executiva apresenta Resumo Executivo, Áreas Críticas e Recomendações ancorados nos números reais da propriedade. Clique em Gerar Relatório PDF para baixar o documento completo pronto para compartilhamento.",
      "The Executive Summary presents an overview, critical areas, and recommendations grounded in the property's data. Select Generate PDF Report to download a complete report for sharing.",
    ],
  },
  {
    title: ["9. Privacidade", "9. Privacy"],
    body: [
      "Cada usuário acessa apenas suas próprias propriedades. Pelo menu de conta, é possível exportar todos os seus dados ou solicitar a exclusão completa da conta.",
      "Each user can access only their own properties. From the account menu, you can export your data or request complete account deletion.",
    ],
  },
];

export function UserManualModal({ onClose }: UserManualModalProps) {
  const { localize: l } = useI18n();
  const closeButtonRef = useRef<HTMLButtonElement | null>(null);

  useEffect(() => {
    const previousFocus = document.activeElement as HTMLElement | null;
    closeButtonRef.current?.focus();

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        onClose();
        return;
      }
      if (event.key === "Tab") {
        event.preventDefault();
        closeButtonRef.current?.focus();
      }
    }

    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("keydown", handleKeyDown);
      previousFocus?.focus?.();
    };
  }, [onClose]);

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 p-4 backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      aria-labelledby="user-manual-title"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div className="flex max-h-[85vh] w-full max-w-3xl flex-col rounded-2xl border border-slate-800 bg-slate-900 text-slate-100 shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-800 px-6 py-4">
          <div className="flex items-center gap-2.5">
            <BookOpenIcon className="h-5 w-5 text-emerald-400" aria-hidden="true" />
            <h2 id="user-manual-title" className="text-base font-bold text-white">
              {l("Manual do Usuário", "User Manual")}
            </h2>
          </div>
          <button
            ref={closeButtonRef}
            type="button"
            onClick={onClose}
            aria-label={l("Fechar manual", "Close manual")}
            className="rounded-lg border border-slate-700 p-1.5 text-slate-300 hover:border-slate-500 hover:text-white cursor-pointer"
          >
            <XMarkIcon className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>

        <div className="overflow-y-auto px-6 py-5 space-y-5">
          <p className="text-xs text-slate-300 leading-relaxed text-justify">
            {l(
              "Ajuda da plataforma no estado atual: primeiro o pedido de acesso, depois propriedades, talhões, leitura de satélite, indicadores, alertas e o PDF.",
              "Help for the platform as it works today: access request first, then properties, plots, satellite readings, indicators, alerts, and the PDF.",
            )}
          </p>

          <div className="space-y-4">
            {MANUAL_SECTIONS.map((section) => (
              <section
                key={section.title[0]}
                className="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-1.5"
              >
                <h3 className="text-sm font-semibold text-emerald-300">
                  {l(section.title[0], section.title[1])}
                </h3>
                <p className="text-xs text-slate-300 leading-relaxed text-justify">
                  {l(section.body[0], section.body[1])}
                </p>
              </section>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
