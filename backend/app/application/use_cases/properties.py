from typing import Any
from uuid import UUID

from app.application.ports.auth_ports import AuditLogPort
from app.application.ports.property_port import PropertyRepositoryPort
from app.domain.property import (
    InvalidPropertyDataError,
    Property,
    PropertyNotFoundError,
)
from app.domain.user import AuditLogEntry

UNSET: Any = object()


class CreatePropertyUseCase:
    """Caso de uso para cadastro de propriedade florestal."""

    def __init__(self, property_repo: PropertyRepositoryPort, audit_repo: AuditLogPort) -> None:
        self._property_repo = property_repo
        self._audit_repo = audit_repo

    def execute(
        self,
        user_id: UUID,
        name: str,
        total_area_ha: float = 0.0,
        latitude: float | None = None,
        longitude: float | None = None,
        boundary_geojson: dict[str, Any] | None = None,
    ) -> Property:
        prop = Property(
            user_id=user_id,
            name=name,
            total_area_ha=total_area_ha,
            latitude=latitude,
            longitude=longitude,
            boundary_geojson=boundary_geojson,
        )
        saved = self._property_repo.create(prop)
        self._audit_repo.record(
            AuditLogEntry(user_id=user_id, action="PROPERTY_CREATED", resource_type="PROPERTY")
        )
        return saved


class ListPropertiesUseCase:
    """Caso de uso para listar propriedades do usuário autenticado."""

    def __init__(self, property_repo: PropertyRepositoryPort) -> None:
        self._property_repo = property_repo

    def execute(self, user_id: UUID) -> list[Property]:
        return self._property_repo.list_by_user(user_id)


class GetPropertyUseCase:
    """Caso de uso para detalhar uma propriedade do usuário."""

    def __init__(self, property_repo: PropertyRepositoryPort) -> None:
        self._property_repo = property_repo

    def execute(self, property_id: UUID, user_id: UUID) -> Property:
        prop = self._property_repo.get_by_id_for_user(property_id=property_id, user_id=user_id)
        if prop is None:
            raise PropertyNotFoundError("Propriedade não encontrada.")
        return prop


class UpdatePropertyUseCase:
    """Caso de uso para atualização parcial de propriedade florestal."""

    def __init__(self, property_repo: PropertyRepositoryPort, audit_repo: AuditLogPort) -> None:
        self._property_repo = property_repo
        self._audit_repo = audit_repo

    def execute(
        self,
        property_id: UUID,
        user_id: UUID,
        name: str | Any = UNSET,
        total_area_ha: float | Any = UNSET,
        latitude: float | None | Any = UNSET,
        longitude: float | None | Any = UNSET,
        boundary_geojson: dict[str, Any] | None | Any = UNSET,
    ) -> Property:
        existing = self._property_repo.get_by_id_for_user(property_id=property_id, user_id=user_id)
        if existing is None:
            raise PropertyNotFoundError("Propriedade não encontrada.")

        resulting_boundary = (
            existing.boundary_geojson if boundary_geojson is UNSET else boundary_geojson
        )
        if (
            resulting_boundary is not None
            and boundary_geojson is UNSET
            and total_area_ha is not UNSET
        ):
            raise InvalidPropertyDataError(
                "Área de propriedade com perímetro definido não pode ser editada manualmente."
            )

        updated = Property(
            id=existing.id,
            user_id=existing.user_id,
            name=existing.name if name is UNSET else name,
            total_area_ha=existing.total_area_ha if total_area_ha is UNSET else total_area_ha,
            latitude=existing.latitude if latitude is UNSET else latitude,
            longitude=existing.longitude if longitude is UNSET else longitude,
            boundary_geojson=(
                existing.boundary_geojson if boundary_geojson is UNSET else boundary_geojson
            ),
            created_at=existing.created_at,
        )
        saved = self._property_repo.update(updated)
        self._audit_repo.record(
            AuditLogEntry(user_id=user_id, action="PROPERTY_UPDATED", resource_type="PROPERTY")
        )
        return saved


class DeletePropertyUseCase:
    """Caso de uso para exclusão de propriedade do usuário."""

    def __init__(self, property_repo: PropertyRepositoryPort, audit_repo: AuditLogPort) -> None:
        self._property_repo = property_repo
        self._audit_repo = audit_repo

    def execute(self, property_id: UUID, user_id: UUID) -> None:
        deleted = self._property_repo.delete_for_user(property_id=property_id, user_id=user_id)
        if not deleted:
            raise PropertyNotFoundError("Propriedade não encontrada.")
        self._audit_repo.record(
            AuditLogEntry(user_id=user_id, action="PROPERTY_DELETED", resource_type="PROPERTY")
        )
