from typing import Protocol
from uuid import UUID

from app.domain.plot import ParsedPlotGeometry, Plot
from app.domain.user import AuditLogEntry


class PlotFileParserPort(Protocol):
    """Estratégia de leitura e normalização de polígonos de um formato específico."""

    def parse(self, content: bytes) -> list[ParsedPlotGeometry]: ...


class PlotParserFactoryPort(Protocol):
    """Fábrica que seleciona o parser adequado pela extensão do arquivo."""

    def get_parser(self, filename: str) -> PlotFileParserPort: ...


class PlotRepositoryPort(Protocol):
    """Porta de persistência para talhões."""

    def create_many(
        self, plots: list[Plot], audit_entry: AuditLogEntry | None = None
    ) -> list[Plot]: ...

    def list_by_property(self, property_id: UUID) -> list[Plot]: ...

    def get_by_id_for_property(self, plot_id: UUID, property_id: UUID) -> Plot | None: ...

    def update(self, plot: Plot, audit_entry: AuditLogEntry | None = None) -> Plot: ...

    def delete_for_property(
        self, plot_id: UUID, property_id: UUID, audit_entry: AuditLogEntry | None = None
    ) -> bool: ...
