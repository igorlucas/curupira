from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.infrastructure.database.models import AccessRequestModel, UserModel
from app.presentation.api.v1.dependencies import get_db_session

router = APIRouter(prefix="/api/v1/access-requests", tags=["Solicitações de Acesso"])


class AccessRequestCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    organization: str | None = Field(default=None, max_length=180)
    phone: str | None = Field(default=None, max_length=40)
    interest: str = Field(min_length=5, max_length=1000)
    lgpd_consent: bool = False

    @field_validator("name", "interest", mode="before")
    @classmethod
    def _strip_required(cls, v: object) -> object:
        return v.strip() if isinstance(v, str) else v

    @field_validator("organization", "phone", mode="before")
    @classmethod
    def _normalize_org(cls, v: object) -> object:
        if isinstance(v, str):
            stripped = v.strip()
            return stripped if stripped else None
        return v


class AccessRequestResponse(BaseModel):
    id: UUID
    name: str
    email: str
    organization: str | None
    phone: str | None
    interest: str
    status: str
    created_at: datetime


@router.post(
    "",
    response_model=AccessRequestResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Solicitar acesso à plataforma",
)
def create_access_request(
    payload: AccessRequestCreate,
    db: Annotated[Session, Depends(get_db_session)],
) -> AccessRequestResponse:
    if not payload.lgpd_consent:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="É obrigatório aceitar a Política de Privacidade (LGPD).",
        )
    normalized_email = payload.email.lower()
    existing_user = (
        db.execute(select(UserModel).where(UserModel.email == normalized_email))
        .scalars()
        .first()
    )
    if existing_user is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Já existe uma conta cadastrada para este e-mail. Faça login.",
        )

    existing = (
        db.execute(
            select(AccessRequestModel).where(
                AccessRequestModel.email == normalized_email,
                AccessRequestModel.status == "pending",
            )
        )
        .scalars()
        .first()
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Já existe uma solicitação de acesso pendente para este e-mail.",
        )

    now = datetime.now(UTC)
    model = AccessRequestModel(
        id=uuid4(),
        name=payload.name.strip(),
        email=normalized_email,
        organization=payload.organization.strip() if payload.organization else None,
        phone=payload.phone.strip() if payload.phone else None,
        interest=payload.interest.strip(),
        status="pending",
        lgpd_consent_at=now,
        created_at=now,
    )
    db.add(model)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if "uq_access_requests_pending_email" in str(exc):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Já existe uma solicitação de acesso pendente para este e-mail.",
            ) from exc
        raise
    return AccessRequestResponse(
        id=model.id,
        name=model.name,
        email=model.email,
        organization=model.organization,
        phone=model.phone,
        interest=model.interest,
        status=model.status,
        created_at=model.created_at,
    )
