from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Literal
from uuid import UUID, uuid4

from app.domain.user import DomainError


class InvalidPlotGeometryError(DomainError):
    """Geometria de talhão inválida, vazia ou fora dos limites geográficos."""


class UnsupportedPlotFormatError(DomainError):
    """Formato de arquivo geoespacial não suportado."""


class PlotNotFoundError(DomainError):
    """Talhão não encontrado."""


@dataclass(frozen=True, slots=True)
class ParsedPlotGeometry:
    """Resultado normalizado do parser de arquivo geoespacial."""

    name: str
    geometry_geojson: dict[str, Any]
    area_ha: float


@dataclass(slots=True)
class Plot:
    """Entidade de domínio representando um talhão florestal."""

    property_id: UUID
    name: str
    geometry_geojson: dict[str, Any]
    area_ha: float
    input_source: Literal["import", "draw"]
    warnings: list[str] = field(default_factory=list)
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        self.name = self.name.strip()
        if not self.name:
            raise InvalidPlotGeometryError("Nome do talhão é obrigatório.")
        if len(self.name) > 180:
            raise InvalidPlotGeometryError("Nome do talhão deve ter no máximo 180 caracteres.")
        if self.area_ha <= 0:
            raise InvalidPlotGeometryError("Área do talhão deve ser maior que zero.")
