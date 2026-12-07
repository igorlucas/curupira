from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import case, select
from sqlalchemy.orm import Session

from app.domain.satellite.cloud_mask import is_observation_stale
from app.domain.satellite.indices import compute_monthly_evolution
from app.domain.satellite.strategies import (
    FireRiskInput,
    MvpBiomassEstimationStrategy,
    MvpFireRiskStrategy,
    PlotBiomassSample,
)
from app.infrastructure.database.models import (
    AlertModel,
    PlotMetricModel,
    PlotModel,
    PropertyModel,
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
    fire_risk_score: float
    critical_plots_count: int
    vigor_loss_area_ha: float
    biomass_variation_pct: float
    biomass_note: str
    last_valid_observation_at: datetime | None
    is_stale: bool
    monthly_evolution: list[MonthlyEvolutionItem]
    alerts: list[AlertItem]


@router.get("/properties/{property_id}/dashboard", response_model=PropertyDashboardResponse)
def get_property_dashboard(
    property_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    db: Annotated[Session, Depends(get_db_session)],
) -> PropertyDashboardResponse:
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

    fire_result = MvpFireRiskStrategy().evaluate(
        FireRiskInput(
            ndmi_mean=sum(latest_ndmis) / len(latest_ndmis) if latest_ndmis else 0.35
        )
    )
    biomass_result = MvpBiomassEstimationStrategy().estimate(biomass_samples)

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

    return PropertyDashboardResponse(
        property_id=prop.id,
        property_name=prop.name,
        monitored_area_ha=monitored_area_ha,
        fire_risk_level=fire_result.level,
        fire_risk_score=fire_result.score,
        critical_plots_count=critical_plots_count,
        vigor_loss_area_ha=vigor_loss_area_ha,
        biomass_variation_pct=biomass_result.monthly_variation_pct,
        biomass_note=biomass_result.note,
        last_valid_observation_at=last_valid_at,
        is_stale=is_stale,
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
                message=a.message,
                created_at=a.created_at,
                updated_at=a.updated_at,
            )
            for a in alert_rows
        ],
    )
