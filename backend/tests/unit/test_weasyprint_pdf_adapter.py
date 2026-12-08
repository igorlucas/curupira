from datetime import UTC, datetime

from app.application.ports.executive_text_port import ExecutiveReportSections
from app.infrastructure.pdf.weasyprint_pdf_adapter import (
    ExecutivePdfAlertRow,
    ExecutivePdfReportData,
    WeasyPrintPDFAdapter,
)


def test_render_html_includes_kpis_alerts_and_observation_date() -> None:
    adapter = WeasyPrintPDFAdapter()
    html = adapter.render_html(
        ExecutivePdfReportData(
            property_name="Fazenda Cassol",
            monitored_area_ha=134223.84,
            fire_risk_level="Moderado",
            fire_risk_score=30.0,
            critical_plots_count=1,
            vigor_loss_area_ha=120.5,
            biomass_variation_pct=2.4,
            last_valid_observation_at=datetime(2026, 11, 12, tzinfo=UTC),
            is_stale=True,
            sections=ExecutiveReportSections(
                resumo_executivo="Resumo teste.",
                areas_criticas="Áreas críticas teste.",
                recomendacoes="Recomendações teste.",
                generated_by="fallback",
            ),
            alerts=(
                ExecutivePdfAlertRow(
                    severity="CRÍTICA",
                    status="Novo",
                    drop_pct=18.5,
                    days_window=15,
                    message="Queda de NDVI no Talhão A",
                ),
            ),
        )
    )

    assert "Fazenda Cassol" in html
    assert "12/11/2026" in html
    assert "Moderado (30.0/100)" in html
    assert "+2.4%" in html
    assert "Queda de NDVI no Talhão A" in html
    assert "Resumo teste." in html
    assert "Recomendações teste." in html
