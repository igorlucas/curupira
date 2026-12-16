import unicodedata
from datetime import UTC, datetime
from typing import Annotated, Literal
from urllib.parse import quote
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response, status
from geoalchemy2.shape import to_shape
from pydantic import BaseModel
from shapely.geometry import mapping
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.application.ports.executive_text_port import (
    ExecutiveAlertSummary,
    ExecutiveMonthlyPoint,
    ExecutiveReportInput,
)
from app.domain.satellite.alerts import (
    format_vigor_alert_message,
    translate_vigor_alert_message,
)
from app.domain.satellite.cloud_mask import is_observation_stale
from app.domain.satellite.indices import compute_monthly_evolution
from app.domain.satellite.strategies import (
    FireRiskInput,
    MvpBiomassEstimationStrategy,
    MvpFireRiskStrategy,
    PlotBiomassSample,
)
from app.infrastructure.ai.executive_text_adapter import LLMExecutiveTextAdapter
from app.infrastructure.config.settings import get_settings
from app.infrastructure.database.models import (
    AlertModel,
    PlotMetricModel,
    PlotModel,
    PropertyModel,
    ReportPdfModel,
    SatelliteObservationModel,
)
from app.infrastructure.pdf.weasyprint_pdf_adapter import (
    ExecutivePdfAlertRow,
    ExecutivePdfReportData,
    WeasyPrintPDFAdapter,
)
from app.presentation.api.v1.alerts import AlertItem
from app.presentation.api.v1.dependencies import get_current_user_id, get_db_session

router = APIRouter(prefix="/api/v1", tags=["Dashboard"])


class MonthlyEvolutionItem(BaseModel):
    month: str
    ndvi_mean: float
    delta_pct: float | None


class PropertyDashboardResponse(BaseModel):
    property_id: UUID
    property_name: str
    monitored_area_ha: float
    fire_risk_level: str
    fire_risk_score: float | None
    critical_plots_count: int
    vigor_loss_area_ha: float
    biomass_variation_pct: float | None
    biomass_note: str
    last_valid_observation_at: datetime | None
    last_observation_at: datetime | None = None
    is_stale: bool
    cloudy_observations_count: int = 0
    monthly_evolution: list[MonthlyEvolutionItem]
    alerts: list[AlertItem]


@router.get("/properties/{property_id}/dashboard", response_model=PropertyDashboardResponse)
def get_property_dashboard(
    property_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    db: Annotated[Session, Depends(get_db_session)],
    lang: Annotated[Literal["pt", "en"] | None, Query()] = None,
    accept_language: Annotated[str | None, Header(alias="Accept-Language")] = None,
) -> PropertyDashboardResponse:
    language = resolve_executive_language(lang, accept_language)
    prop = (
        db.execute(
            select(PropertyModel).where(
                PropertyModel.id == property_id,
                PropertyModel.user_id == user_id,
            )
        )
        .scalars()
        .first()
    )
    if prop is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Propriedade não encontrada.",
        )

    plots = (
        db.execute(select(PlotModel).where(PlotModel.property_id == property_id))
        .scalars()
        .all()
    )
    plot_ids = [p.id for p in plots]
    monitored_area_ha = sum(p.area_ha for p in plots) if plots else prop.total_area_ha

    metrics_by_plot: dict[UUID, list[PlotMetricModel]] = {pid: [] for pid in plot_ids}
    all_metrics: list[PlotMetricModel] = []
    if plot_ids:
        all_metrics = (
            db.execute(
                select(PlotMetricModel)
                .where(PlotMetricModel.plot_id.in_(plot_ids))
                .order_by(PlotMetricModel.captured_at.asc())
            )
            .scalars()
            .all()
        )
        for m in all_metrics:
            metrics_by_plot[m.plot_id].append(m)

    severity_order = case((AlertModel.severity == "CRÍTICA", 0), else_=1)
    alert_rows = (
        db.execute(
            select(AlertModel)
            .where(AlertModel.property_id == property_id)
            .order_by(severity_order, AlertModel.created_at.desc())
        )
        .scalars()
        .all()
    )
    plot_names = {plot.id: plot.name for plot in plots}

    active_critical_plot_ids = {
        a.plot_id for a in alert_rows if a.severity == "CRÍTICA" and a.status != "Resolvido"
    }
    active_loss_plot_ids = {a.plot_id for a in alert_rows if a.status != "Resolvido"}

    latest_ndmis: list[float] = []
    biomass_samples: list[PlotBiomassSample] = []
    critical_plots_count = 0

    for plot in plots:
        p_metrics = metrics_by_plot.get(plot.id, [])
        latest_ndvi = p_metrics[-1].ndvi_mean if p_metrics else None
        if p_metrics:
            latest_ndmis.append(p_metrics[-1].ndmi_mean)
        if len(p_metrics) >= 2:
            biomass_samples.append(
                PlotBiomassSample(
                    area_ha=plot.area_ha,
                    previous_ndvi=p_metrics[-2].ndvi_mean,
                    current_ndvi=p_metrics[-1].ndvi_mean,
                )
            )
        if plot.id in active_critical_plot_ids or (latest_ndvi is not None and latest_ndvi < 0.40):
            critical_plots_count += 1

    vigor_loss_area_ha = sum(
        p.area_ha for p in plots if p.id in active_loss_plot_ids
    )

    if not all_metrics:
        fire_risk_level = "Indisponível"
        fire_risk_score: float | None = None
        biomass_variation_pct: float | None = None
        biomass_note = "Aguardando primeira leitura válida de satélite."
    else:
        fire_result = MvpFireRiskStrategy().evaluate(
            FireRiskInput(
                ndmi_mean=sum(latest_ndmis) / len(latest_ndmis) if latest_ndmis else 0.35
            )
        )
        biomass_result = MvpBiomassEstimationStrategy().estimate(biomass_samples)
        fire_risk_level = fire_result.level
        fire_risk_score = fire_result.score
        biomass_variation_pct = biomass_result.monthly_variation_pct
        biomass_note = biomass_result.note

    last_valid_at = all_metrics[-1].captured_at if all_metrics else None
    is_stale = is_observation_stale(last_valid_at, datetime.now(UTC))

    evolution = [
        MonthlyEvolutionItem(
            month=pt.month,
            ndvi_mean=pt.ndvi_mean,
            delta_pct=pt.delta_pct,
        )
        for pt in compute_monthly_evolution(
            [(m.captured_at, m.ndvi_mean) for m in all_metrics]
        )
    ]

    cloudy_observations_count = 0
    last_observation_at: datetime | None = None
    if plot_ids:
        cloudy_observations_count = (
            db.execute(
                select(func.count(SatelliteObservationModel.id)).where(
                    SatelliteObservationModel.plot_id.in_(plot_ids),
                    SatelliteObservationModel.status == "CLOUDY_SKIPPED",
                )
            ).scalar()
            or 0
        )
        last_observation_at = db.execute(
            select(func.max(SatelliteObservationModel.captured_at)).where(
                SatelliteObservationModel.plot_id.in_(plot_ids)
            )
        ).scalar()

    return PropertyDashboardResponse(
        property_id=prop.id,
        property_name=prop.name,
        monitored_area_ha=monitored_area_ha,
        fire_risk_level=fire_risk_level,
        fire_risk_score=fire_risk_score,
        critical_plots_count=critical_plots_count,
        vigor_loss_area_ha=vigor_loss_area_ha,
        biomass_variation_pct=biomass_variation_pct,
        biomass_note=biomass_note,
        last_valid_observation_at=last_valid_at,
        last_observation_at=last_observation_at,
        is_stale=is_stale,
        cloudy_observations_count=cloudy_observations_count,
        monthly_evolution=evolution,
        alerts=[
            AlertItem(
                id=a.id,
                property_id=a.property_id,
                plot_id=a.plot_id,
                severity=a.severity,
                status=a.status,
                drop_pct=a.drop_pct,
                days_window=a.days_window,
                message=format_vigor_alert_message(
                    plot_names.get(a.plot_id, "Talhão"),
                    a.drop_pct,
                    a.days_window,
                    language,
                )
                if a.message and language == "en"
                else translate_vigor_alert_message(
                    a.message,
                    a.drop_pct,
                    a.days_window,
                    language,
                ),
                created_at=a.created_at,
                updated_at=a.updated_at,
            )
            for a in alert_rows
        ],
    )


class MapLayerPlotItem(BaseModel):
    plot_id: UUID
    name: str
    area_ha: float
    geometry: dict
    latest_ndvi: float | None
    latest_ndmi: float | None
    fire_risk_level: str
    is_critical: bool
    ndvi_color: str
    last_valid_observation_at: datetime | None


class MapLayersResponse(BaseModel):
    property_id: UUID
    plots: list[MapLayerPlotItem]


def _ndvi_to_color(ndvi: float | None) -> str:
    if ndvi is None:
        return "#64748b"
    if ndvi < 0.40:
        return "#ef4444"
    if ndvi < 0.60:
        return "#f59e0b"
    return "#10b981"


@router.get("/properties/{property_id}/map-layers", response_model=MapLayersResponse)
def get_property_map_layers(
    property_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    db: Annotated[Session, Depends(get_db_session)],
) -> MapLayersResponse:
    prop = (
        db.execute(
            select(PropertyModel).where(
                PropertyModel.id == property_id,
                PropertyModel.user_id == user_id,
            )
        )
        .scalars()
        .first()
    )
    if prop is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Propriedade não encontrada.",
        )

    plots = (
        db.execute(select(PlotModel).where(PlotModel.property_id == property_id))
        .scalars()
        .all()
    )
    plot_ids = [p.id for p in plots]
    latest_metric_by_plot: dict[UUID, PlotMetricModel] = {}
    if plot_ids:
        metrics = (
            db.execute(
                select(PlotMetricModel)
                .where(PlotMetricModel.plot_id.in_(plot_ids))
                .order_by(PlotMetricModel.captured_at.asc())
            )
            .scalars()
            .all()
        )
        for m in metrics:
            latest_metric_by_plot[m.plot_id] = m

    active_critical_plot_ids = set(
        db.execute(
            select(AlertModel.plot_id).where(
                AlertModel.property_id == property_id,
                AlertModel.severity == "CRÍTICA",
                AlertModel.status != "Resolvido",
            )
        )
        .scalars()
        .all()
    )

    items: list[MapLayerPlotItem] = []
    for plot in plots:
        metric = latest_metric_by_plot.get(plot.id)
        ndvi = metric.ndvi_mean if metric else None
        ndmi = metric.ndmi_mean if metric else None
        fire = MvpFireRiskStrategy().evaluate(
            FireRiskInput(ndmi_mean=ndmi if ndmi is not None else 0.35)
        )
        is_critical = (
            plot.id in active_critical_plot_ids
            or (ndvi is not None and ndvi < 0.40)
            or fire.level in {"Alto", "Crítico"}
        )
        items.append(
            MapLayerPlotItem(
                plot_id=plot.id,
                name=plot.name,
                area_ha=plot.area_ha,
                geometry=dict(mapping(to_shape(plot.polygon_geom))),
                latest_ndvi=ndvi,
                latest_ndmi=ndmi,
                fire_risk_level=fire.level,
                is_critical=is_critical,
                ndvi_color=_ndvi_to_color(ndvi),
                last_valid_observation_at=metric.captured_at if metric else None,
            )
        )

    return MapLayersResponse(property_id=prop.id, plots=items)


class ExecutiveSummaryResponse(BaseModel):
    property_id: UUID
    resumo_executivo: str
    areas_criticas: str
    recomendacoes: str
    generated_by: str
    language: Literal["pt", "en"]


def resolve_executive_language(
    lang: Literal["pt", "en"] | None,
    accept_language: str | None,
) -> Literal["pt", "en"]:
    if lang in {"pt", "en"}:
        return lang

    preferences: list[tuple[float, int, str]] = []
    if accept_language:
        for index, item in enumerate(accept_language.split(",")):
            parts = [part.strip() for part in item.split(";")]
            tag = parts[0].lower()
            if not tag:
                continue

            quality = 1.0
            for parameter in parts[1:]:
                if not parameter.lower().startswith("q="):
                    continue
                try:
                    quality = float(parameter[2:].strip())
                except ValueError:
                    quality = 0.0
                break

            if not 0.0 <= quality <= 1.0:
                quality = 0.0
            if quality > 0:
                preferences.append((quality, index, tag))

    preferences.sort(key=lambda preference: (-preference[0], preference[1]))
    for _, _, tag in preferences:
        if tag == "*" or tag.startswith("en") or tag.startswith("pt"):
            if tag.startswith("en"):
                return "en"
            if tag.startswith("pt"):
                return "pt"
            return "pt"
    return "pt"


@router.get(
    "/properties/{property_id}/executive-summary",
    response_model=ExecutiveSummaryResponse,
)
def get_property_executive_summary(
    property_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    db: Annotated[Session, Depends(get_db_session)],
    lang: Annotated[Literal["pt", "en"] | None, Query()] = None,
    accept_language: Annotated[str | None, Header(alias="Accept-Language")] = None,
) -> ExecutiveSummaryResponse:
    language = resolve_executive_language(lang, accept_language)
    dashboard = get_property_dashboard(
        property_id=property_id,
        user_id=user_id,
        db=db,
        lang=language,
        accept_language=None,
    )
    settings = get_settings()
    generator = LLMExecutiveTextAdapter(
        api_key=settings.llm_api_key,
        api_url=settings.llm_api_url,
        model=settings.llm_model,
        timeout_seconds=settings.llm_timeout_seconds,
    )
    sections = generator.generate(
        ExecutiveReportInput(
            property_name=dashboard.property_name,
            monitored_area_ha=dashboard.monitored_area_ha,
            fire_risk_level=dashboard.fire_risk_level,
            fire_risk_score=dashboard.fire_risk_score,
            critical_plots_count=dashboard.critical_plots_count,
            vigor_loss_area_ha=dashboard.vigor_loss_area_ha,
            biomass_variation_pct=dashboard.biomass_variation_pct,
            last_valid_observation_at=dashboard.last_valid_observation_at,
            is_stale=dashboard.is_stale,
            monthly_evolution=tuple(
                ExecutiveMonthlyPoint(
                    month=pt.month,
                    ndvi_mean=pt.ndvi_mean,
                    delta_pct=pt.delta_pct,
                )
                for pt in dashboard.monthly_evolution
            ),
            alerts=tuple(
                ExecutiveAlertSummary(
                    severity=a.severity,
                    status=a.status,
                    drop_pct=a.drop_pct,
                    days_window=a.days_window,
                    message=a.message,
                )
                for a in dashboard.alerts
                if a.status != "Resolvido"
            ),
        ),
        language,
    )
    return ExecutiveSummaryResponse(
        property_id=dashboard.property_id,
        resumo_executivo=sections.resumo_executivo,
        areas_criticas=sections.areas_criticas,
        recomendacoes=sections.recomendacoes,
        generated_by=sections.generated_by,
        language=language,
    )


@router.post("/properties/{property_id}/reports/pdf")
def export_property_pdf_report(
    property_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    db: Annotated[Session, Depends(get_db_session)],
    lang: Annotated[Literal["pt", "en"] | None, Query()] = None,
    accept_language: Annotated[str | None, Header(alias="Accept-Language")] = None,
) -> Response:
    language = resolve_executive_language(lang, accept_language)
    dashboard = get_property_dashboard(
        property_id=property_id,
        user_id=user_id,
        db=db,
        lang=language,
        accept_language=None,
    )
    settings = get_settings()
    generator = LLMExecutiveTextAdapter(
        api_key=settings.llm_api_key,
        api_url=settings.llm_api_url,
        model=settings.llm_model,
        timeout_seconds=settings.llm_timeout_seconds,
    )
    active_alerts = [a for a in dashboard.alerts if a.status != "Resolvido"]
    sections = generator.generate(
        ExecutiveReportInput(
            property_name=dashboard.property_name,
            monitored_area_ha=dashboard.monitored_area_ha,
            fire_risk_level=dashboard.fire_risk_level,
            fire_risk_score=dashboard.fire_risk_score,
            critical_plots_count=dashboard.critical_plots_count,
            vigor_loss_area_ha=dashboard.vigor_loss_area_ha,
            biomass_variation_pct=dashboard.biomass_variation_pct,
            last_valid_observation_at=dashboard.last_valid_observation_at,
            is_stale=dashboard.is_stale,
            monthly_evolution=tuple(
                ExecutiveMonthlyPoint(
                    month=pt.month,
                    ndvi_mean=pt.ndvi_mean,
                    delta_pct=pt.delta_pct,
                )
                for pt in dashboard.monthly_evolution
            ),
            alerts=tuple(
                ExecutiveAlertSummary(
                    severity=a.severity,
                    status=a.status,
                    drop_pct=a.drop_pct,
                    days_window=a.days_window,
                    message=a.message,
                )
                for a in active_alerts
            ),
        ),
        language,
    )
    now = datetime.now(UTC)
    ascii_name = (
        unicodedata.normalize("NFKD", dashboard.property_name)
        .encode("ascii", "ignore")
        .decode("ascii")
    )
    safe_name = "".join(
        ch if ch.isascii() and (ch.isalnum() or ch in ("-", "_")) else "_"
        for ch in ascii_name
    ).strip("_") or "propriedade"
    report_prefix = "executive-report-curupira" if language == "en" else "relatorio-curupira"
    filename = f"{report_prefix}-{safe_name}-{now.strftime('%Y%m%d')}.pdf"

    pdf_bytes = WeasyPrintPDFAdapter().generate_pdf(
        ExecutivePdfReportData(
            property_name=dashboard.property_name,
            monitored_area_ha=dashboard.monitored_area_ha,
            fire_risk_level=dashboard.fire_risk_level,
            fire_risk_score=dashboard.fire_risk_score,
            critical_plots_count=dashboard.critical_plots_count,
            vigor_loss_area_ha=dashboard.vigor_loss_area_ha,
            biomass_variation_pct=dashboard.biomass_variation_pct,
            last_valid_observation_at=dashboard.last_valid_observation_at,
            is_stale=dashboard.is_stale,
            sections=sections,
            alerts=tuple(
                ExecutivePdfAlertRow(
                    severity=a.severity,
                    status=a.status,
                    drop_pct=a.drop_pct,
                    days_window=a.days_window,
                    message=a.message,
                )
                for a in active_alerts
            ),
            generated_at=now,
            language=language,
        )
    )

    db.add(
        ReportPdfModel(
            id=uuid4(),
            property_id=dashboard.property_id,
            user_id=user_id,
            filename=filename,
            generated_by=sections.generated_by,
            last_valid_observation_at=dashboard.last_valid_observation_at,
            created_at=now,
        )
    )
    db.commit()

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f'attachment; filename="{filename}"; filename*=UTF-8\'\'{quote(filename)}'
            )
        },
    )
