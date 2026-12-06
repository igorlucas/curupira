import json
from uuid import UUID

from geoalchemy2.functions import ST_AsGeoJSON
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.domain.plot import Plot
from app.domain.user import AuditLogEntry
from app.infrastructure.database.models import AuditLogModel, PlotModel


class PostgresPlotRepository:
    """Repositório PostgreSQL/PostGIS para talhões florestais."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def create_many(
        self, plots: list[Plot], audit_entry: AuditLogEntry | None = None
    ) -> list[Plot]:
        for plot in plots:
            geom_expr = func.ST_SetSRID(
                func.ST_GeomFromGeoJSON(json.dumps(plot.geometry_geojson)),
                4326,
            )
            model = PlotModel(
                id=plot.id,
                property_id=plot.property_id,
                name=plot.name,
                polygon_geom=geom_expr,
                area_ha=plot.area_ha,
                input_source=plot.input_source,
                created_at=plot.created_at,
            )
            self._session.add(model)
        if audit_entry is not None:
            self._session.add(
                AuditLogModel(
                    id=audit_entry.id,
                    user_id=audit_entry.user_id,
                    action=audit_entry.action,
                    resource_type=audit_entry.resource_type,
                    occurred_at=audit_entry.occurred_at,
                )
            )
        self._session.commit()
        return plots

    def list_by_property(self, property_id: UUID) -> list[Plot]:
        stmt = (
            select(
                PlotModel.id,
                PlotModel.property_id,
                PlotModel.name,
                ST_AsGeoJSON(PlotModel.polygon_geom).label("geojson_str"),
                PlotModel.area_ha,
                PlotModel.input_source,
                PlotModel.created_at,
            )
            .where(PlotModel.property_id == property_id)
            .order_by(PlotModel.created_at.asc())
        )
        rows = self._session.execute(stmt).all()
        return [
            Plot(
                id=row.id,
                property_id=row.property_id,
                name=row.name,
                geometry_geojson=json.loads(row.geojson_str),
                area_ha=row.area_ha,
                input_source=row.input_source,
                created_at=row.created_at,
            )
            for row in rows
        ]
