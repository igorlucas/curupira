from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from geoalchemy2.shape import to_shape
from pydantic import BaseModel
from shapely.geometry import mapping
from sqlalchemy import case, select
from sqlalchemy.orm import Session

from app.application.use_cases.process_plot_satellite import process_plot_observation
from app.infrastructure.database.models import AlertModel, PlotModel, PropertyModel
from app.infrastructure.satellite.copernicus_stac_adapter import CopernicusSTACAdapter
from app.presentation.api.v1.dependencies import get_current_user_id, get_db_session

router = APIRouter(prefix="/api/v1", tags=["Alertas"])


class AlertItem(BaseModel):
    id: UUID
    property_id: UUID
    plot_id: UUID
    severity: str
    status: str
    drop_pct: float
    days_window: int
    message: str
    created_at: datetime
    updated_at: datetime


class AlertStatusUpdateBody(BaseModel):
    status: Literal["Novo", "Inspeção Agendada", "Resolvido"]


class ProcessAlertsResponse(BaseModel):
    processed_scenes: int


@router.post("/properties/{property_id}/alerts/process", response_model=ProcessAlertsResponse)
def process_property_alerts(
    property_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    db: Annotated[Session, Depends(get_db_session)],
) -> ProcessAlertsResponse:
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
    catalog = CopernicusSTACAdapter()
    bind = db.get_bind()
    plot_jobs = [(p.id, dict(mapping(to_shape(p.polygon_geom)))) for p in plots]

    def _run_plot(job: tuple[UUID, dict]) -> int:
        plot_id, geom_geojson = job
        with Session(bind) as plot_db:
            count = process_plot_observation(
                db=plot_db,
                catalog=catalog,
                plot_id=plot_id,
                geometry_geojson=geom_geojson,
            )
            plot_db.commit()
            return count

    total_processed = 0
    if plot_jobs:
        with ThreadPoolExecutor(max_workers=min(4, len(plot_jobs))) as executor:
            total_processed = sum(executor.map(_run_plot, plot_jobs))
    return ProcessAlertsResponse(processed_scenes=total_processed)


@router.get("/properties/{property_id}/alerts", response_model=list[AlertItem])
def list_property_alerts(
    property_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    db: Annotated[Session, Depends(get_db_session)],
) -> list[AlertItem]:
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

    severity_order = case((AlertModel.severity == "CRÍTICA", 0), else_=1)
    rows = (
        db.execute(
            select(AlertModel)
            .where(AlertModel.property_id == property_id)
            .order_by(severity_order, AlertModel.created_at.desc())
        )
        .scalars()
        .all()
    )
    return [
        AlertItem(
            id=row.id,
            property_id=row.property_id,
            plot_id=row.plot_id,
            severity=row.severity,
            status=row.status,
            drop_pct=row.drop_pct,
            days_window=row.days_window,
            message=row.message,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )
        for row in rows
    ]


@router.patch("/alerts/{alert_id}", response_model=AlertItem)
def update_alert_status(
    alert_id: UUID,
    payload: AlertStatusUpdateBody,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    db: Annotated[Session, Depends(get_db_session)],
) -> AlertItem:
    alert = (
        db.execute(
            select(AlertModel)
            .join(PropertyModel, AlertModel.property_id == PropertyModel.id)
            .where(AlertModel.id == alert_id, PropertyModel.user_id == user_id)
        )
        .scalars()
        .first()
    )
    if alert is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alerta não encontrado.",
        )

    alert.status = payload.status
    alert.updated_at = datetime.now(UTC)
    db.commit()
    return AlertItem(
        id=alert.id,
        property_id=alert.property_id,
        plot_id=alert.plot_id,
        severity=alert.severity,
        status=alert.status,
        drop_pct=alert.drop_pct,
        days_window=alert.days_window,
        message=alert.message,
        created_at=alert.created_at,
        updated_at=alert.updated_at,
    )
