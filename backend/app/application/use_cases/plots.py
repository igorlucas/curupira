from typing import Any
from uuid import UUID

from app.application.ports.auth_ports import AuditLogPort
from app.application.ports.plot_port import PlotParserFactoryPort, PlotRepositoryPort
from app.application.ports.property_port import PropertyRepositoryPort
from app.domain.plot import ParsedPlotGeometry, Plot
from app.domain.property import PropertyNotFoundError
from app.domain.user import AuditLogEntry


class ImportPlotsUseCase:
    """Caso de uso para importação de talhões via GeoJSON, KML ou Shapefile."""

    def __init__(
        self,
        property_repo: PropertyRepositoryPort,
        plot_repo: PlotRepositoryPort,
        parser_factory: PlotParserFactoryPort,
        audit_repo: AuditLogPort,
    ) -> None:
        self._property_repo = property_repo
        self._plot_repo = plot_repo
        self._parser_factory = parser_factory
        self._audit_repo = audit_repo

    def execute(
        self,
        property_id: UUID,
        user_id: UUID,
        filename: str,
        content: bytes,
    ) -> list[Plot]:
        prop = self._property_repo.get_by_id_for_user(property_id=property_id, user_id=user_id)
        if prop is None:
            raise PropertyNotFoundError("Propriedade não encontrada.")

        parser = self._parser_factory.get_parser(filename)
        parsed_items = parser.parse(content)
        plots = [
            Plot(
                property_id=property_id,
                name=item.name,
                geometry_geojson=item.geometry_geojson,
                area_ha=item.area_ha,
                input_source="import",
            )
            for item in parsed_items
        ]
        saved = self._plot_repo.create_many(plots)
        self._audit_repo.record(
            AuditLogEntry(user_id=user_id, action="PLOTS_IMPORTED", resource_type="PLOT")
        )
        return saved


class CreateDrawnPlotUseCase:
    """Caso de uso para cadastro de talhão desenhado manualmente no mapa."""

    def __init__(
        self,
        property_repo: PropertyRepositoryPort,
        plot_repo: PlotRepositoryPort,
        geometry_validator: Any,
        audit_repo: AuditLogPort,
    ) -> None:
        self._property_repo = property_repo
        self._plot_repo = plot_repo
        self._geometry_validator = geometry_validator
        self._audit_repo = audit_repo

    def execute(
        self,
        property_id: UUID,
        user_id: UUID,
        name: str,
        geometry_geojson: dict[str, Any],
    ) -> Plot:
        prop = self._property_repo.get_by_id_for_user(property_id=property_id, user_id=user_id)
        if prop is None:
            raise PropertyNotFoundError("Propriedade não encontrada.")

        normalized: ParsedPlotGeometry = self._geometry_validator(name, geometry_geojson)
        plot = Plot(
            property_id=property_id,
            name=normalized.name,
            geometry_geojson=normalized.geometry_geojson,
            area_ha=normalized.area_ha,
            input_source="draw",
        )
        saved = self._plot_repo.create_many([plot])[0]
        self._audit_repo.record(
            AuditLogEntry(user_id=user_id, action="PLOT_DRAWN", resource_type="PLOT")
        )
        return saved


class ListPlotsUseCase:
    """Caso de uso para listar talhões de uma propriedade do usuário."""

    def __init__(
        self,
        property_repo: PropertyRepositoryPort,
        plot_repo: PlotRepositoryPort,
    ) -> None:
        self._property_repo = property_repo
        self._plot_repo = plot_repo

    def execute(self, property_id: UUID, user_id: UUID) -> list[Plot]:
        prop = self._property_repo.get_by_id_for_user(property_id=property_id, user_id=user_id)
        if prop is None:
            raise PropertyNotFoundError("Propriedade não encontrada.")
        return self._plot_repo.list_by_property(property_id)
