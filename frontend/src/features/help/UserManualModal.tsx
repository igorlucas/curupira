import { BookOpenIcon, XMarkIcon } from "@heroicons/react/24/outline";
import { useEffect, useRef } from "react";

interface UserManualModalProps {
  onClose: () => void;
}

const MANUAL_SECTIONS: { title: string; body: string }[] = [
  {
    title: "1. Propriedades e Perímetros",
    body: "Na barra lateral, cadastre uma nova propriedade informando o nome e desenhando o perímetro no mapa ou importando um arquivo GeoJSON. Quando a propriedade possui perímetro vinculado, a área total em hectares é calculada automaticamente.",
  },
  {
    title: "2. Gestão de Talhões",
    body: "Selecione uma propriedade para desenhar talhões manualmente no mapa ou importar em lote (GeoJSON, KML ou Shapefile). Todos os talhões são validados espacialmente dentro do perímetro da propriedade.",
  },
  {
    title: "3. Satélite Sentinel-2 e Cobertura de Nuvens",
    body: "Clique em Atualizar no Dashboard Executivo para consultar o catálogo Copernicus Sentinel-2. O sistema aplica máscara de nuvens (SCL) e busca primeiro nos últimos 30 dias (expandindo para 90 dias se ainda não houver leitura limpa). Se todas as cenas recentes estiverem nubladas, o painel informa a última passagem do satélite e aguarda uma coleta limpa.",
  },
  {
    title: "4. Indicadores do Dashboard",
    body: "A Área Monitorada soma os talhões cadastrados; o Risco de Incêndio (Baixo, Moderado, Alto ou Crítico) combina umidade espectral (NDMI) e quedas recentes; Talhões Críticos e Perda de Vigor destacam áreas com queda relevante de NDVI; e Biomassa (% mês) estima a variação relativa mensal entre leituras limpas.",
  },
  {
    title: "5. Alertas e Inspeção Priorizada",
    body: "Quando qualquer talhão sofre queda acentuada de NDVI entre leituras limpas, um alerta é gerado automaticamente. Acompanhe e atualize o status de campo entre Novo, Inspeção Agendada e Resolvido.",
  },
  {
    title: "6. Síntese Executiva e Relatório PDF",
    body: "A Síntese Executiva apresenta Resumo Executivo, Áreas Críticas e Recomendações ancorados nos números reais da propriedade. Clique em Gerar Relatório PDF para baixar o documento completo pronto para compartilhamento.",
  },
  {
    title: "7. Privacidade",
    body: "Cada usuário acessa apenas suas próprias propriedades. Pelo menu de conta, é possível exportar todos os seus dados ou solicitar a exclusão completa da conta.",
  },
];

export function UserManualModal({ onClose }: UserManualModalProps) {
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
              Manual do Usuário — Curupira
            </h2>
          </div>
          <button
            ref={closeButtonRef}
            type="button"
            onClick={onClose}
            aria-label="Fechar manual"
            className="rounded-lg border border-slate-700 p-1.5 text-slate-300 hover:border-slate-500 hover:text-white cursor-pointer"
          >
            <XMarkIcon className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>

        <div className="overflow-y-auto px-6 py-5 space-y-5">
          <p className="text-xs text-slate-300 leading-relaxed text-justify">
            Guia rápido de usabilidade do portal Curupira para monitoramento florestal com
            imagens Sentinel-2, indicadores de vigor e risco, alertas de campo e exportação de
            relatórios executivos em PDF.
          </p>

          <div className="space-y-4">
            {MANUAL_SECTIONS.map((section) => (
              <section
                key={section.title}
                className="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-1.5"
              >
                <h3 className="text-sm font-semibold text-emerald-300">{section.title}</h3>
                <p className="text-xs text-slate-300 leading-relaxed text-justify">
                  {section.body}
                </p>
              </section>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
