from datetime import UTC, datetime

import numpy as np

from app.application.ports.executive_text_port import (
    ExecutiveAlertSummary,
    ExecutiveMonthlyPoint,
    ExecutiveReportInput,
)
from app.application.ports.satellite_port import BandClip
from app.domain.satellite.alerts import evaluate_vigor_drop_alert
from app.domain.satellite.cloud_mask import evaluate_scl_mask
from app.domain.satellite.indices import compute_vegetation_indices
from app.domain.satellite.strategies import (
    FireRiskInput,
    MvpBiomassEstimationStrategy,
    MvpFireRiskStrategy,
    PlotBiomassSample,
)
from app.infrastructure.ai.executive_text_adapter import LLMExecutiveTextAdapter
from app.infrastructure.pdf.weasyprint_pdf_adapter import (
    ExecutivePdfAlertRow,
    ExecutivePdfReportData,
    WeasyPrintPDFAdapter,
)


def test_e2e_silviculture_pipeline_with_brazilian_polygon() -> None:
    """Valida o pipeline completo (SCL -> NDVI/NDMI -> alerta -> síntese -> PDF)."""
    # Polígono de referência em área de silvicultura na Amazônia Legal / Rondônia
    brazilian_polygon = {
        "type": "Polygon",
        "coordinates": [
            [
                [-63.8500, -10.8500],
                [-63.8400, -10.8500],
                [-63.8400, -10.8600],
                [-63.8500, -10.8600],
                [-63.8500, -10.8500],
            ]
        ],
    }
    assert brazilian_polygon["type"] == "Polygon"

    # 1. Máscara SCL: 80% vegetação (classe 4) e 20% nuvem (classe 9) -> VALID (>= 70%)
    scl_arr = np.full((10, 10), 4, dtype=np.uint8)
    scl_arr[:2, :] = 9
    scl = scl_arr.tolist()
    mask_result = evaluate_scl_mask(scl)
    assert mask_result.status == "VALID"
    assert mask_result.valid_pixel_ratio == 0.8

    # 2. Índices espectrais: leitura anterior saudável vs leitura atual com queda de vigor
    prev_clip = BandClip(
        b04=np.full((10, 10), 0.05, dtype=np.float32).tolist(),
        b08=np.full((10, 10), 0.35, dtype=np.float32).tolist(),
        b11=np.full((10, 10), 0.22, dtype=np.float32).tolist(),
        scl=scl,
    )
    curr_clip = BandClip(
        b04=np.full((10, 10), 0.10, dtype=np.float32).tolist(),
        b08=np.full((10, 10), 0.28, dtype=np.float32).tolist(),
        b11=np.full((10, 10), 0.26, dtype=np.float32).tolist(),
        scl=scl,
    )
    prev_indices = compute_vegetation_indices(prev_clip, mask_result.valid_mask)
    curr_indices = compute_vegetation_indices(curr_clip, mask_result.valid_mask)
    assert prev_indices.ndvi_mean > curr_indices.ndvi_mean

    # 3. Alerta de queda de vigor
    alert = evaluate_vigor_drop_alert(
        plot_name="Talhão Piloto RO",
        reference_ndvi=prev_indices.ndvi_mean,
        current_ndvi=curr_indices.ndvi_mean,
        days_window=15,
        observation_status=mask_result.status,
    )
    assert alert is not None
    assert alert.severity in {"MODERADA", "CRÍTICA"}

    # 4. Estratégias de risco de incêndio e biomassa
    fire = MvpFireRiskStrategy().evaluate(
        FireRiskInput(ndmi_mean=curr_indices.ndmi_mean)
    )
    biomass = MvpBiomassEstimationStrategy().estimate(
        [
            PlotBiomassSample(
                area_ha=120.0,
                previous_ndvi=prev_indices.ndvi_mean,
                current_ndvi=curr_indices.ndvi_mean,
            )
        ]
    )

    # 5. Síntese executiva (fallback determinístico sem PII) e HTML do PDF
    obs_at = datetime(2026, 11, 12, tzinfo=UTC)
    sections = LLMExecutiveTextAdapter(api_key=None).generate(
        ExecutiveReportInput(
            property_name="Fazenda Piloto RO",
            monitored_area_ha=120.0,
            fire_risk_level=fire.level,
            fire_risk_score=fire.score,
            critical_plots_count=1,
            vigor_loss_area_ha=120.0,
            biomass_variation_pct=biomass.monthly_variation_pct,
            last_valid_observation_at=obs_at,
            is_stale=True,
            monthly_evolution=(
                ExecutiveMonthlyPoint(
                    month="2026-11",
                    ndvi_mean=curr_indices.ndvi_mean,
                    delta_pct=-15.0,
                ),
            ),
            alerts=(
                ExecutiveAlertSummary(
                    severity=alert.severity,
                    status="Novo",
                    drop_pct=alert.drop_pct,
                    days_window=alert.days_window,
                    message=alert.message,
                ),
            ),
        )
    )
    assert sections.generated_by == "fallback"

    html = WeasyPrintPDFAdapter().render_html(
        ExecutivePdfReportData(
            property_name="Fazenda Piloto RO",
            monitored_area_ha=120.0,
            fire_risk_level=fire.level,
            fire_risk_score=fire.score,
            critical_plots_count=1,
            vigor_loss_area_ha=120.0,
            biomass_variation_pct=biomass.monthly_variation_pct,
            last_valid_observation_at=obs_at,
            is_stale=True,
            sections=sections,
            alerts=(
                ExecutivePdfAlertRow(
                    severity=alert.severity,
                    status="Novo",
                    drop_pct=alert.drop_pct,
                    days_window=alert.days_window,
                    message=alert.message,
                ),
            ),
        )
    )
    assert "Fazenda Piloto RO" in html
    assert "12/11/2026" in html
    assert alert.severity in html
