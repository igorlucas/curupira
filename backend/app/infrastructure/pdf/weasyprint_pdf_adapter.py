from dataclasses import dataclass
from datetime import UTC, datetime
from html import escape

from app.application.ports.executive_text_port import ExecutiveReportSections
from app.domain.satellite.alerts import translate_vigor_alert_message
from app.infrastructure.ai.executive_text_adapter import (
    translate_alert_severity,
    translate_alert_status,
    translate_fire_risk_level,
)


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
    language: str = "pt"


class WeasyPrintPDFAdapter:
    """Compila template HTML/CSS limpo em PDF usando WeasyPrint."""

    def render_html(self, data: ExecutivePdfReportData) -> str:
        generated_at = data.generated_at or datetime.now(UTC)
        is_en = data.language == "en"
        obs_str = (
            (
                data.last_valid_observation_at.strftime("%m/%d/%Y")
                if is_en
                else data.last_valid_observation_at.strftime("%d/%m/%Y")
            )
            if data.last_valid_observation_at
            else ("No clean reading recorded" if is_en else "Nenhuma leitura limpa registrada")
        )
        stale_badge = (
            (
                '<span class="badge warn">Stale &gt; 20 days (clouds or no collection)</span>'
                if is_en
                else '<span class="badge warn">Defasagem &gt; 20 dias (nuvens ou sem coleta)</span>'
            )
            if data.is_stale
            else (
                '<span class="badge ok">Recent reading</span>'
                if is_en
                else '<span class="badge ok">Leitura recente</span>'
            )
        )
        score_str = f"{data.fire_risk_score:.1f}/100" if data.fire_risk_score is not None else "—"
        biomass_str = (
            f"{data.biomass_variation_pct:+.1f}%"
            if data.biomass_variation_pct is not None
            else "—"
        )
        source_label = (
            ("AI Grounded" if is_en else "IA Fundamentada")
            if data.sections.generated_by == "llm"
            else ("Deterministic" if is_en else "Determinístico")
        )
        generated_format = "%m/%d/%Y %H:%M UTC" if is_en else "%d/%m/%Y %H:%M UTC"
        fire_risk_label = translate_fire_risk_level(
            data.fire_risk_level,
            data.language,
        )
        footer_source = (
            "Sentinel-2 spectral data (Copernicus)"
            if is_en
            else "Dados espectrais Sentinel-2 (Copernicus)"
        )

        alerts_rows = ""
        if data.alerts:
            for a in data.alerts:
                translated_message = translate_vigor_alert_message(
                    a.message,
                    a.drop_pct,
                    a.days_window,
                    data.language,
                )
                alerts_rows += (
                    "<tr>"
                    f"<td>{escape(translate_alert_severity(a.severity, data.language))}</td>"
                    f"<td>{escape(translate_alert_status(a.status, data.language))}</td>"
                    f"<td>-{a.drop_pct:.1f}% ({a.days_window}d)</td>"
                    f"<td>{escape(translated_message)}</td>"
                    "</tr>"
                )
        else:
            alerts_rows = (
                '<tr><td colspan="4" class="muted">'
                + (
                    "No active vigor-drop alert recorded."
                    if is_en
                    else "Nenhum alerta ativo de queda de vigor registrado."
                )
                + "</td></tr>"
            )

        text = {
            "title": "Executive Report" if is_en else "Relatório Executivo",
            "generated": "Generated" if is_en else "Gerado",
            "last": "Last clean Sentinel-2 reading" if is_en else "Última leitura Sentinel-2 limpa",
            "area": "Monitored Area" if is_en else "Área Monitorada",
            "fire": "Fire Risk" if is_en else "Risco de Incêndio",
            "critical": "Critical Plots" if is_en else "Talhões Críticos",
            "loss": "Vigor Loss" if is_en else "Perda de Vigor",
            "biomass": "Biomass (% month)" if is_en else "Biomassa (% mês)",
            "summary": "Executive Summary" if is_en else "Resumo Executivo",
            "areas": "Critical Areas" if is_en else "Áreas Críticas",
            "recommendations": "Recommendations" if is_en else "Recomendações",
            "severity": "Severity" if is_en else "Severidade",
            "status": "Status" if is_en else "Status",
            "drop": "NDVI Drop" if is_en else "Queda NDVI",
            "detail": "Detail" if is_en else "Detalhe",
            "footer": "Intelligent Forestry" if is_en else "Silvicultura Inteligente",
        }

        return f"""<!DOCTYPE html>
<html lang="{"en" if is_en else "pt-BR"}">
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
    <h1>{text["title"]} — {escape(data.property_name)}</h1>
    <div class="meta">
      {text["generated"]}{": " if is_en else " em "}{generated_at.strftime(generated_format)} &bull;
      {text["last"]}: <strong>{escape(obs_str)}</strong> &bull;
      {stale_badge}
    </div>
  </header>

  <section class="kpis">
    <div class="kpi">
      <div class="kpi-label">{text["area"]}</div>
      <div class="kpi-value">{data.monitored_area_ha:,.2f} ha</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">{text["fire"]}</div>
      <div class="kpi-value">{escape(fire_risk_label)} ({score_str})</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">{text["critical"]}</div>
      <div class="kpi-value">{data.critical_plots_count}</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">{text["loss"]}</div>
      <div class="kpi-value">{data.vigor_loss_area_ha:,.2f} ha</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">{text["biomass"]}</div>
      <div class="kpi-value">{biomass_str}</div>
    </div>
  </section>

  <h2>{text["summary"]} ({source_label})</h2>
  <p>{escape(data.sections.resumo_executivo)}</p>

  <h2>{text["areas"]}</h2>
  <p>{escape(data.sections.areas_criticas)}</p>

  <table>
    <thead>
      <tr>
        <th>{text["severity"]}</th>
        <th>{text["status"]}</th>
        <th>{text["drop"]}</th>
        <th>{text["detail"]}</th>
      </tr>
    </thead>
    <tbody>
      {alerts_rows}
    </tbody>
  </table>

  <h2>{text["recommendations"]}</h2>
  <p>{escape(data.sections.recomendacoes)}</p>

  <footer>
    Curupira &mdash; {text["footer"]} &bull; {footer_source}
  </footer>
</body>
</html>"""

    def generate_pdf(self, data: ExecutivePdfReportData) -> bytes:
        from weasyprint import HTML

        html_content = self.render_html(data)
        return HTML(string=html_content).write_pdf()
