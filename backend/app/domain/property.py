from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from app.domain.user import DomainError


class PropertyNotFoundError(DomainError):
    """Propriedade não encontrada ou inacessível para o usuário."""


class InvalidPropertyDataError(DomainError):
    """Dados geográficos ou cadastrais inválidos para a propriedade."""


@dataclass(slots=True)
class Property:
    """Entidade de domínio representando uma propriedade florestal."""

    user_id: UUID
    name: str
    total_area_ha: float = 0.0
    latitude: float | None = None
    longitude: float | None = None
    boundary_geojson: dict[str, Any] | None = None
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        self.name = self.name.strip()
        if len(self.name) < 2:
            raise InvalidPropertyDataError("Nome da propriedade deve ter ao menos 2 caracteres.")
        if self.total_area_ha < 0:
            raise InvalidPropertyDataError("Área total não pode ser negativa.")
        if (self.latitude is None) != (self.longitude is None):
            raise InvalidPropertyDataError(
                "Latitude e longitude devem ser informadas em conjunto."
            )
        if self.latitude is not None and not (-90.0 <= self.latitude <= 90.0):
            raise InvalidPropertyDataError("Latitude deve estar entre -90 e 90.")
        if self.longitude is not None and not (-180.0 <= self.longitude <= 180.0):
            raise InvalidPropertyDataError("Longitude deve estar entre -180 e 180.")
