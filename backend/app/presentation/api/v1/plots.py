from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pydantic import BaseModel, Field

from app.application.ports.auth_ports import AuditLogPort
from app.application.ports.plot_port import PlotParserFactoryPort, PlotRepositoryPort
from app.application.ports.property_port import PropertyRepositoryPort
from app.application.use_cases.plots import (
    CreateDrawnPlotUseCase,
    DeletePlotUseCase,
    ImportPlotsUseCase,
    ListPlotsUseCase,
    UpdatePlotUseCase,
)
from app.domain.plot import (
    InvalidPlotGeometryError,
    Plot,
    PlotNotFoundError,
    UnsupportedPlotFormatError,
)
from app.domain.property import PropertyNotFoundError
from app.infrastructure.geo.plot_parsers import validate_and_normalize_geometry
from app.presentation.api.v1.dependencies import (
    get_audit_repo,
    get_current_user_id,
    get_plot_parser_factory,
    get_plot_repo,
    get_property_repo,
)

router = APIRouter(prefix="/api/v1/properties/{property_id}/plots", tags=["Talhões"])
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB


class PlotDrawRequest(BaseModel):
    name: str = Field(min_length=1, max_length=180)
    geometry: dict[str, Any]


class PlotUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=180)
    geometry: dict[str, Any] | None = None


class PlotResponse(BaseModel):
    id: UUID
    property_id: UUID
    name: str
    geometry: dict[str, Any]
    area_ha: float
    input_source: str
    warnings: list[str] = []
    created_at: datetime

    @classmethod
    def from_domain(cls, plot: Plot) -> "PlotResponse":
        return cls(
            id=plot.id,
            property_id=plot.property_id,
            name=plot.name,
            geometry=plot.geometry_geojson,
            area_ha=plot.area_ha,
            input_source=plot.input_source,
            warnings=plot.warnings,
            created_at=plot.created_at,
        )


@router.post(
    "/import",
    response_model=list[PlotResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Importar talhões via GeoJSON, KML ou Shapefile (.zip)",
)
async def import_plots(
    property_id: UUID,
    file: Annotated[UploadFile, File(...)],
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    property_repo: Annotated[PropertyRepositoryPort, Depends(get_property_repo)],
    plot_repo: Annotated[PlotRepositoryPort, Depends(get_plot_repo)],
    parser_factory: Annotated[PlotParserFactoryPort, Depends(get_plot_parser_factory)],
    audit_repo: Annotated[AuditLogPort, Depends(get_audit_repo)],
) -> list[PlotResponse]:
    content = bytearray()
    while chunk := await file.read(1024 * 1024):
        content.extend(chunk)
        if len(content) > MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail="Arquivo excede o limite máximo de 10 MB.",
            )
    use_case = ImportPlotsUseCase(
        property_repo=property_repo,
        plot_repo=plot_repo,
        parser_factory=parser_factory,
        audit_repo=audit_repo,
    )
    try:
        plots = use_case.execute(
            property_id=property_id,
            user_id=user_id,
            filename=file.filename or "",
            content=bytes(content),
        )
    except PropertyNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except (InvalidPlotGeometryError, UnsupportedPlotFormatError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
        ) from exc
    return [PlotResponse.from_domain(p) for p in plots]


@router.post(
    "",
    response_model=PlotResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Salvar talhão desenhado manualmente no mapa",
)
def create_drawn_plot(
    property_id: UUID,
    payload: PlotDrawRequest,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    property_repo: Annotated[PropertyRepositoryPort, Depends(get_property_repo)],
    plot_repo: Annotated[PlotRepositoryPort, Depends(get_plot_repo)],
    audit_repo: Annotated[AuditLogPort, Depends(get_audit_repo)],
) -> PlotResponse:
    use_case = CreateDrawnPlotUseCase(
        property_repo=property_repo,
        plot_repo=plot_repo,
        geometry_validator=validate_and_normalize_geometry,
        audit_repo=audit_repo,
    )
    try:
        plot = use_case.execute(
            property_id=property_id,
            user_id=user_id,
            name=payload.name,
            geometry_geojson=payload.geometry,
        )
    except PropertyNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except InvalidPlotGeometryError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
        ) from exc
    return PlotResponse.from_domain(plot)


@router.patch("/{plot_id}", response_model=PlotResponse)
def update_plot(
    property_id: UUID,
    plot_id: UUID,
    payload: PlotUpdateRequest,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    property_repo: Annotated[PropertyRepositoryPort, Depends(get_property_repo)],
    plot_repo: Annotated[PlotRepositoryPort, Depends(get_plot_repo)],
    audit_repo: Annotated[AuditLogPort, Depends(get_audit_repo)],
) -> PlotResponse:
    use_case = UpdatePlotUseCase(
        property_repo=property_repo,
        plot_repo=plot_repo,
        geometry_validator=validate_and_normalize_geometry,
        audit_repo=audit_repo,
    )
    try:
        plot = use_case.execute(
            property_id=property_id,
            plot_id=plot_id,
            user_id=user_id,
            name=payload.name,
            geometry_geojson=payload.geometry,
        )
    except (PropertyNotFoundError, PlotNotFoundError) as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except InvalidPlotGeometryError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
        ) from exc
    return PlotResponse.from_domain(plot)


@router.delete("/{plot_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_plot(
    property_id: UUID,
    plot_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    property_repo: Annotated[PropertyRepositoryPort, Depends(get_property_repo)],
    plot_repo: Annotated[PlotRepositoryPort, Depends(get_plot_repo)],
    audit_repo: Annotated[AuditLogPort, Depends(get_audit_repo)],
) -> None:
    use_case = DeletePlotUseCase(
        property_repo=property_repo,
        plot_repo=plot_repo,
        audit_repo=audit_repo,
    )
    try:
        use_case.execute(property_id=property_id, plot_id=plot_id, user_id=user_id)
    except (PropertyNotFoundError, PlotNotFoundError) as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("", response_model=list[PlotResponse], summary="Listar talhões da propriedade")
def list_plots(
    property_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    property_repo: Annotated[PropertyRepositoryPort, Depends(get_property_repo)],
    plot_repo: Annotated[PlotRepositoryPort, Depends(get_plot_repo)],
) -> list[PlotResponse]:
    try:
        plots = ListPlotsUseCase(property_repo=property_repo, plot_repo=plot_repo).execute(
            property_id=property_id, user_id=user_id
        )
    except PropertyNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return [PlotResponse.from_domain(p) for p in plots]
