from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, Field

from app.application.ports.auth_ports import AuditLogPort
from app.application.ports.property_port import PropertyRepositoryPort
from app.application.use_cases.properties import (
    UNSET,
    CreatePropertyUseCase,
    DeletePropertyUseCase,
    GetPropertyUseCase,
    ListPropertiesUseCase,
    UpdatePropertyUseCase,
)
from app.domain.property import InvalidPropertyDataError, Property, PropertyNotFoundError
from app.presentation.api.v1.dependencies import (
    get_audit_repo,
    get_current_user_id,
    get_property_repo,
)

router = APIRouter(prefix="/api/v1/properties", tags=["Propriedades"])


class PropertyCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=180)
    total_area_ha: float = Field(default=0.0, ge=0.0)
    latitude: float | None = Field(default=None, ge=-90.0, le=90.0)
    longitude: float | None = Field(default=None, ge=-180.0, le=180.0)


class PropertyUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=180)
    total_area_ha: float | None = Field(default=None, ge=0.0)
    latitude: float | None = Field(default=None, ge=-90.0, le=90.0)
    longitude: float | None = Field(default=None, ge=-180.0, le=180.0)


class PropertyResponse(BaseModel):
    id: UUID
    name: str
    total_area_ha: float
    latitude: float | None
    longitude: float | None
    created_at: datetime

    @classmethod
    def from_domain(cls, prop: Property) -> "PropertyResponse":
        return cls(
            id=prop.id,
            name=prop.name,
            total_area_ha=prop.total_area_ha,
            latitude=prop.latitude,
            longitude=prop.longitude,
            created_at=prop.created_at,
        )


@router.post(
    "",
    response_model=PropertyResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Cadastrar propriedade florestal",
)
def create_property(
    payload: PropertyCreateRequest,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    property_repo: Annotated[PropertyRepositoryPort, Depends(get_property_repo)],
    audit_repo: Annotated[AuditLogPort, Depends(get_audit_repo)],
) -> PropertyResponse:
    use_case = CreatePropertyUseCase(property_repo=property_repo, audit_repo=audit_repo)
    try:
        prop = use_case.execute(
            user_id=user_id,
            name=payload.name,
            total_area_ha=payload.total_area_ha,
            latitude=payload.latitude,
            longitude=payload.longitude,
        )
    except InvalidPropertyDataError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
        ) from exc
    return PropertyResponse.from_domain(prop)


@router.get("", response_model=list[PropertyResponse], summary="Listar propriedades do usuário")
def list_properties(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    property_repo: Annotated[PropertyRepositoryPort, Depends(get_property_repo)],
) -> list[PropertyResponse]:
    props = ListPropertiesUseCase(property_repo=property_repo).execute(user_id=user_id)
    return [PropertyResponse.from_domain(p) for p in props]


@router.get(
    "/{property_id}",
    response_model=PropertyResponse,
    summary="Detalhar propriedade florestal",
)
def get_property(
    property_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    property_repo: Annotated[PropertyRepositoryPort, Depends(get_property_repo)],
) -> PropertyResponse:
    try:
        prop = GetPropertyUseCase(property_repo=property_repo).execute(
            property_id=property_id, user_id=user_id
        )
    except PropertyNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return PropertyResponse.from_domain(prop)


@router.patch(
    "/{property_id}",
    response_model=PropertyResponse,
    summary="Atualizar propriedade florestal",
)
def update_property(
    property_id: UUID,
    payload: PropertyUpdateRequest,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    property_repo: Annotated[PropertyRepositoryPort, Depends(get_property_repo)],
    audit_repo: Annotated[AuditLogPort, Depends(get_audit_repo)],
) -> PropertyResponse:
    use_case = UpdatePropertyUseCase(property_repo=property_repo, audit_repo=audit_repo)
    fields = payload.model_fields_set
    try:
        prop = use_case.execute(
            property_id=property_id,
            user_id=user_id,
            name=payload.name if "name" in fields else UNSET,
            total_area_ha=payload.total_area_ha if "total_area_ha" in fields else UNSET,
            latitude=payload.latitude if "latitude" in fields else UNSET,
            longitude=payload.longitude if "longitude" in fields else UNSET,
        )
    except PropertyNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except InvalidPropertyDataError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
        ) from exc
    return PropertyResponse.from_domain(prop)


@router.delete(
    "/{property_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Excluir propriedade florestal",
)
def delete_property(
    property_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    property_repo: Annotated[PropertyRepositoryPort, Depends(get_property_repo)],
    audit_repo: Annotated[AuditLogPort, Depends(get_audit_repo)],
) -> Response:
    try:
        DeletePropertyUseCase(property_repo=property_repo, audit_repo=audit_repo).execute(
            property_id=property_id, user_id=user_id
        )
    except PropertyNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
