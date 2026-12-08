from dataclasses import dataclass
from datetime import UTC, datetime
from html import escape

from app.application.ports.executive_text_port import ExecutiveReportSections


@dataclass(frozen=True)
class ExecutivePdfAlertRow:
    """Linha de alerta para tabela de áreas críticas no PDF."""

    severity: str
    status: str
    drop_pct: float
    days_window: int
    message: str


@dataclass(frozen=True)
class ExecutivePdfReportData:
    """Dados estruturados para compilação do Relatório Executivo em PDF."""

    property_name: str
    monitored_area_ha: float
    fire_risk_level: str
    fire_risk_score: float | None
    critical_plots_count: int
    vigor_loss_area_ha: float
    biomass_variation_pct: float | None
    last_valid_observation_at: datetime | None
    is_stale: bool
    sections: ExecutiveReportSections
    alerts: tuple[ExecutivePdfAlertRow, ...] = ()
    generated_at: datetime | None = None


class WeasyPrintPDFAdapter:
    """Compila template HTML/CSS limpo em PDF usando WeasyPrint."""

    def render_html(self, data: ExecutivePdfReportData) -> str:
        generated_at = data.generated_at or datetime.now(UTC)
        obs_str = (
            data.last_valid_observation_at.strftime("%d/%m/%Y")
            if data.last_valid_observation_at
            else "Nenhuma leitura limpa registrada"
        )
        stale_badge = (
            '<span class="badge warn">Defasagem &gt; 20 dias (nuvens ou sem coleta)</span>'
            if data.is_stale
            else '<span class="badge ok">Leitura recente</span>'
        )
        score_str = f"{data.fire_risk_score:.1f}/100" if data.fire_risk_score is not None else "—"
        biomass_str = (
            f"{data.biomass_variation_pct:+.1f}%"
            if data.biomass_variation_pct is not None
            else "—"
        )
        source_label = "IA Grounded" if data.sections.generated_by == "llm" else "Determinístico"

        alerts_rows = ""
        if data.alerts:
            for a in data.alerts:
                alerts_rows += (
                    "<tr>"
                    f"<td>{escape(a.severity)}</td>"
                    f"<td>{escape(a.status)}</td>"
                    f"<td>-{a.drop_pct:.1f}% ({a.days_window}d)</td>"
                    f"<td>{escape(a.message)}</td>"
                    "</tr>"
                )
        else:
            alerts_rows = (
                '<tr><td colspan="4" class="muted">'
                "Nenhum alerta ativo de queda de vigor registrado."
                "</td></tr>"
            )

        return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8" />
<style>
  @page {{ size: A4; margin: 18mm 16mm; }}
  body {{ font-family: sans-serif; color: #0f172a; font-size: 11px; line-height: 1.5; }}
  header {{ border-bottom: 2px solid #059669; padding-bottom: 10px; margin-bottom: 16px; }}
  h1 {{ font-size: 18px; margin: 0 0 4px 0; color: #064e3b; }}
  .meta {{ font-size: 10px; color: #475569; }}
  .badge {{
    display: inline-block; padding: 2px 6px; border-radius: 4px;
    font-size: 9px; font-weight: bold;
  }}
  .badge.ok {{ background: #d1fae5; color: #065f46; }}
  .badge.warn {{ background: #fef3c7; color: #92400e; }}
  .kpis {{
    display: table; width: 100%; border-collapse: separate;
    border-spacing: 8px 0; margin: 0 -8px 16px -8px;
  }}
  .kpi {{
    display: table-cell; width: 20%; border: 1px solid #cbd5e1;
    border-radius: 6px; padding: 8px; background: #f8fafc;
  }}
  .kpi-label {{ font-size: 9px; color: #64748b; text-transform: uppercase; margin-bottom: 4px; }}
  .kpi-value {{ font-size: 14px; font-weight: bold; color: #0f172a; }}
  h2 {{
    font-size: 13px; color: #065f46; border-bottom: 1px solid #e2e8f0;
    padding-bottom: 4px; margin: 14px 0 6px 0;
  }}
  p {{ margin: 0 0 8px 0; text-align: justify; }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 6px; font-size: 10px; }}
  th, td {{ border: 1px solid #cbd5e1; padding: 6px; text-align: left; }}
  th {{ background: #f1f5f9; color: #334155; }}
  .muted {{ color: #64748b; text-align: center; }}
  footer {{
    margin-top: 18px; font-size: 9px; color: #64748b;
    border-top: 1px solid #e2e8f0; padding-top: 6px;
  }}
</style>
</head>
<body>
  <header>
    <h1>Relatório Executivo — {escape(data.property_name)}</h1>
    <div class="meta">
      Gerado em {generated_at.strftime("%d/%m/%Y %H:%M UTC")} &bull;
      Última leitura Sentinel-2 limpa: <strong>{escape(obs_str)}</strong> &bull;
      {stale_badge}
    </div>
  </header>

  <section class="kpis">
    <div class="kpi">
      <div class="kpi-label">Área Monitorada</div>
      <div class="kpi-value">{data.monitored_area_ha:,.2f} ha</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Risco de Incêndio</div>
      <div class="kpi-value">{escape(data.fire_risk_level)} ({score_str})</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Talhões Críticos</div>
      <div class="kpi-value">{data.critical_plots_count}</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Perda de Vigor</div>
      <div class="kpi-value">{data.vigor_loss_area_ha:,.2f} ha</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Biomassa (% mês)</div>
      <div class="kpi-value">{biomass_str}</div>
    </div>
  </section>

  <h2>Resumo Executivo ({source_label})</h2>
  <p>{escape(data.sections.resumo_executivo)}</p>

  <h2>Áreas Críticas</h2>
  <p>{escape(data.sections.areas_criticas)}</p>

  <table>
    <thead>
      <tr>
        <th>Severidade</th>
        <th>Status</th>
        <th>Queda NDVI</th>
        <th>Detalhe</th>
      </tr>
    </thead>
    <tbody>
      {alerts_rows}
    </tbody>
  </table>

  <h2>Recomendações</h2>
  <p>{escape(data.sections.recomendacoes)}</p>

  <footer>
    Curupira &mdash; Silvicultura Inteligente &bull; Dados espectrais Sentinel-2 (Copernicus)
  </footer>
</body>
</html>"""

    def generate_pdf(self, data: ExecutivePdfReportData) -> bytes:
        from weasyprint import HTML

        html_content = self.render_html(data)
        return HTML(string=html_content).write_pdf()
