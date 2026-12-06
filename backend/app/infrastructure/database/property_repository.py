import json
from uuid import UUID

from geoalchemy2.functions import ST_X, ST_Y, ST_AsGeoJSON
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.domain.property import Property, PropertyNotFoundError
from app.infrastructure.database.models import PropertyModel


class PostgresPropertyRepository:
    """Repositório PostgreSQL/PostGIS para propriedades florestais."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, prop: Property) -> Property:
        centroid = (
            func.ST_SetSRID(func.ST_MakePoint(prop.longitude, prop.latitude), 4326)
            if prop.latitude is not None and prop.longitude is not None
            else None
        )
        boundary_geom = (
            func.ST_SetSRID(func.ST_GeomFromGeoJSON(json.dumps(prop.boundary_geojson)), 4326)
            if prop.boundary_geojson is not None
            else None
        )
        model = PropertyModel(
            id=prop.id,
            user_id=prop.user_id,
            name=prop.name,
            total_area_ha=prop.total_area_ha,
            centroid=centroid,
            boundary_geom=boundary_geom,
            created_at=prop.created_at,
        )
        self._session.add(model)
        self._session.commit()
        return self.get_by_id_for_user(prop.id, prop.user_id) or prop

    def list_by_user(self, user_id: UUID) -> list[Property]:
        stmt = (
            select(
                PropertyModel.id,
                PropertyModel.user_id,
                PropertyModel.name,
                PropertyModel.total_area_ha,
                ST_Y(PropertyModel.centroid).label("latitude"),
                ST_X(PropertyModel.centroid).label("longitude"),
                ST_AsGeoJSON(PropertyModel.boundary_geom).label("boundary_str"),
                PropertyModel.created_at,
            )
            .where(PropertyModel.user_id == user_id)
            .order_by(PropertyModel.created_at.desc())
        )
        rows = self._session.execute(stmt).all()
        return [
            Property(
                id=row.id,
                user_id=row.user_id,
                name=row.name,
                total_area_ha=row.total_area_ha,
                latitude=row.latitude,
                longitude=row.longitude,
                boundary_geojson=json.loads(row.boundary_str) if row.boundary_str else None,
                created_at=row.created_at,
            )
            for row in rows
        ]

    def get_by_id_for_user(self, property_id: UUID, user_id: UUID) -> Property | None:
        stmt = select(
            PropertyModel.id,
            PropertyModel.user_id,
            PropertyModel.name,
            PropertyModel.total_area_ha,
            ST_Y(PropertyModel.centroid).label("latitude"),
            ST_X(PropertyModel.centroid).label("longitude"),
            ST_AsGeoJSON(PropertyModel.boundary_geom).label("boundary_str"),
            PropertyModel.created_at,
        ).where(PropertyModel.id == property_id, PropertyModel.user_id == user_id)
        row = self._session.execute(stmt).first()
        if row is None:
            return None
        return Property(
            id=row.id,
            user_id=row.user_id,
            name=row.name,
            total_area_ha=row.total_area_ha,
            latitude=row.latitude,
            longitude=row.longitude,
            boundary_geojson=json.loads(row.boundary_str) if row.boundary_str else None,
            created_at=row.created_at,
        )

    def update(self, prop: Property) -> Property:
        model = self._session.scalar(
            select(PropertyModel).where(
                PropertyModel.id == prop.id,
                PropertyModel.user_id == prop.user_id,
            )
        )
        if model is None:
            raise PropertyNotFoundError("Propriedade não encontrada.")
        model.name = prop.name
        model.total_area_ha = prop.total_area_ha
        model.centroid = (
            func.ST_SetSRID(func.ST_MakePoint(prop.longitude, prop.latitude), 4326)
            if prop.latitude is not None and prop.longitude is not None
            else None
        )
        model.boundary_geom = (
            func.ST_SetSRID(func.ST_GeomFromGeoJSON(json.dumps(prop.boundary_geojson)), 4326)
            if prop.boundary_geojson is not None
            else None
        )
        self._session.commit()
        return self.get_by_id_for_user(prop.id, prop.user_id) or prop

    def delete_for_user(self, property_id: UUID, user_id: UUID) -> bool:
        model = self._session.scalar(
            select(PropertyModel).where(
                PropertyModel.id == property_id,
                PropertyModel.user_id == user_id,
            )
        )
        if model is None:
            return False
        self._session.delete(model)
        self._session.commit()
        return True
