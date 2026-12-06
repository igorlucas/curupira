from typing import Any
from uuid import UUID

from shapely.geometry import shape

from app.application.ports.auth_ports import AuditLogPort
from app.application.ports.plot_port import PlotParserFactoryPort, PlotRepositoryPort
from app.application.ports.property_port import PropertyRepositoryPort
from app.domain.plot import InvalidPlotGeometryError, ParsedPlotGeometry, Plot
from app.domain.property import Property, PropertyNotFoundError
from app.domain.user import AuditLogEntry


def _attach_spatial_warnings(
    prop: Property,
    existing_plots: list[Plot],
    new_plots: list[Plot],
    strict_boundary: bool = False,
) -> None:
    """Valida perímetro da fazenda (opcionalmente bloqueante) e adiciona avisos de área."""
    boundary_shape = shape(prop.boundary_geojson) if prop.boundary_geojson else None
    total_plots_ha = sum(p.area_ha for p in existing_plots) + sum(p.area_ha for p in new_plots)
    area_exceeded = prop.total_area_ha > 0 and total_plots_ha > prop.total_area_ha

    for plot in new_plots:
        warnings: list[str] = []
        if boundary_shape is not None:
            plot_shape = shape(plot.geometry_geojson)
            if not boundary_shape.covers(plot_shape):
                if strict_boundary:
                    raise InvalidPlotGeometryError(
                        "O talhão deve estar contido dentro do perímetro da propriedade."
                    )
                warnings.append("Talhão fora ou parcialmente fora do perímetro da fazenda.")
        if area_exceeded:
            warnings.append(
                f"Soma dos talhões ({total_plots_ha:.2f} ha) excede a área declarada "
                f"({prop.total_area_ha:.2f} ha)."
            )
        plot.warnings = warnings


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
        existing_plots = self._plot_repo.list_by_property(property_id)
        _attach_spatial_warnings(prop, existing_plots, plots, strict_boundary=True)
        audit_entry = AuditLogEntry(
            user_id=user_id, action="PLOTS_IMPORTED", resource_type="PLOT"
        )
        return self._plot_repo.create_many(plots, audit_entry=audit_entry)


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
        existing_plots = self._plot_repo.list_by_property(property_id)
        _attach_spatial_warnings(prop, existing_plots, [plot], strict_boundary=True)
        audit_entry = AuditLogEntry(user_id=user_id, action="PLOT_DRAWN", resource_type="PLOT")
        return self._plot_repo.create_many([plot], audit_entry=audit_entry)[0]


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
        plots = self._plot_repo.list_by_property(property_id)
        _attach_spatial_warnings(prop, [], plots)
        return plots
