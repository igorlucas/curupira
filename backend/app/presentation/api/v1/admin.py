from datetime import UTC, datetime
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.application.ports.auth_ports import PasswordHasherPort
from app.infrastructure.database.models import AccessRequestModel, UserModel
from app.presentation.api.v1.dependencies import (
    get_current_user_id,
    get_db_session,
    get_password_hasher,
)

router = APIRouter(prefix="/api/v1/admin", tags=["Administração"])


def require_admin(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    db: Annotated[Session, Depends(get_db_session)],
) -> UUID:
    user = db.get(UserModel, user_id)
    if user is None or user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acesso restrito a administradores.",
        )
    return user_id


class AdminAccessRequestItem(BaseModel):
    id: UUID
    name: str
    email: str
    organization: str | None
    phone: str | None
    interest: str
    status: str
    created_at: datetime


class ApproveAccessRequestBody(BaseModel):
    password: str = Field(min_length=8, max_length=128)


class AdminAccessRequestUpdateBody(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    organization: str | None = Field(default=None, max_length=180)
    phone: str | None = Field(default=None, max_length=40)
    interest: str | None = Field(default=None, min_length=5, max_length=1000)

    @field_validator("name", "interest", mode="before")
    @classmethod
    def _strip_optional_required(cls, v: object) -> object:
        return v.strip() if isinstance(v, str) else v

    @field_validator("organization", "phone", mode="before")
    @classmethod
    def _normalize_optional(cls, v: object) -> object:
        if isinstance(v, str):
            stripped = v.strip()
            return stripped if stripped else None
        return v


class AdminUserItem(BaseModel):
    id: UUID
    name: str
    email: str
    role: str
    created_at: datetime


class AdminUserCreateBody(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: Literal["admin", "user"] = "user"
    lgpd_consent: bool = False

    @field_validator("name", mode="before")
    @classmethod
    def _strip_name(cls, v: object) -> object:
        return v.strip() if isinstance(v, str) else v


class AdminUserUpdateBody(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    email: EmailStr | None = None
    password: str | None = Field(default=None, min_length=8, max_length=128)
    role: Literal["admin", "user"] | None = None

    @field_validator("name", mode="before")
    @classmethod
    def _strip_name(cls, v: object) -> object:
        return v.strip() if isinstance(v, str) else v


@router.get("/access-requests", response_model=list[AdminAccessRequestItem])
def list_access_requests(
    _admin_id: Annotated[UUID, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db_session)],
) -> list[AdminAccessRequestItem]:
    rows = (
        db.execute(select(AccessRequestModel).order_by(AccessRequestModel.created_at.desc()))
        .scalars()
        .all()
    )
    return [
        AdminAccessRequestItem(
            id=r.id,
            name=r.name,
            email=r.email,
            organization=r.organization,
            phone=r.phone,
            interest=r.interest,
            status=r.status,
            created_at=r.created_at,
        )
        for r in rows
    ]


@router.post("/access-requests/{request_id}/approve", response_model=AdminUserItem)
def approve_access_request(
    request_id: UUID,
    payload: ApproveAccessRequestBody,
    _admin_id: Annotated[UUID, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db_session)],
    password_hasher: Annotated[PasswordHasherPort, Depends(get_password_hasher)],
) -> AdminUserItem:
    req = db.get(AccessRequestModel, request_id)
    if req is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Solicitação não encontrada."
        )
    if req.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Solicitação já foi processada.",
        )
    if req.lgpd_consent_at is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Solicitação sem registro de consentimento LGPD não pode ser aprovada.",
        )

    existing_user = (
        db.execute(select(UserModel).where(UserModel.email == req.email)).scalars().first()
    )
    if existing_user is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Já existe um usuário cadastrado com este e-mail.",
        )

    now = datetime.now(UTC)
    new_user = UserModel(
        id=uuid4(),
        name=req.name,
        email=req.email,
        password_hash=password_hasher.hash(payload.password),
        role="user",
        lgpd_consent_at=req.lgpd_consent_at,
        created_at=now,
    )
    req.status = "approved"
    db.add(new_user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Já existe um usuário cadastrado com este e-mail.",
        ) from exc
    return AdminUserItem(
        id=new_user.id,
        name=new_user.name,
        email=new_user.email,
        role=new_user.role,
        created_at=new_user.created_at,
    )

    db.commit()


@router.post("/access-requests/{request_id}/reject", response_model=AdminAccessRequestItem)
def reject_access_request(
    request_id: UUID,
    _admin_id: Annotated[UUID, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db_session)],
) -> AdminAccessRequestItem:
    req = db.get(AccessRequestModel, request_id)
    if req is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Solicitação não encontrada."
        )
    if req.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Solicitação já foi processada.",
        )
    req.status = "rejected"
    db.commit()
    return AdminAccessRequestItem(
        id=req.id,
        name=req.name,
        email=req.email,
        organization=req.organization,
        phone=req.phone,
        interest=req.interest,
        status=req.status,
        created_at=req.created_at,
    )


@router.patch("/access-requests/{request_id}", response_model=AdminAccessRequestItem)
def update_access_request(
    request_id: UUID,
    payload: AdminAccessRequestUpdateBody,
    _admin_id: Annotated[UUID, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db_session)],
) -> AdminAccessRequestItem:
    req = db.get(AccessRequestModel, request_id)
    if req is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Solicitação não encontrada."
        )
    if payload.name is not None:
        req.name = payload.name
    if "organization" in payload.model_fields_set:
        req.organization = payload.organization
    if "phone" in payload.model_fields_set:
        req.phone = payload.phone
    if payload.interest is not None:
        req.interest = payload.interest
    db.commit()
    return AdminAccessRequestItem(
        id=req.id,
        name=req.name,
        email=req.email,
        organization=req.organization,
        phone=req.phone,
        interest=req.interest,
        status=req.status,
        created_at=req.created_at,
    )


@router.delete("/access-requests/{request_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_access_request(
    request_id: UUID,
    _admin_id: Annotated[UUID, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db_session)],
) -> None:
    req = db.get(AccessRequestModel, request_id)
    if req is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Solicitação não encontrada."
        )
    db.delete(req)
    db.commit()


@router.get("/users", response_model=list[AdminUserItem])
def list_users(
    _admin_id: Annotated[UUID, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db_session)],
) -> list[AdminUserItem]:
    rows = db.execute(select(UserModel).order_by(UserModel.created_at.desc())).scalars().all()
    return [
        AdminUserItem(
            id=u.id,
            name=u.name,
            email=u.email,
            role=u.role,
            created_at=u.created_at,
        )
        for u in rows
    ]


@router.post("/users", response_model=AdminUserItem, status_code=status.HTTP_201_CREATED)
def create_user_by_admin(
    payload: AdminUserCreateBody,
    _admin_id: Annotated[UUID, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db_session)],
    password_hasher: Annotated[PasswordHasherPort, Depends(get_password_hasher)],
) -> AdminUserItem:
    if not payload.lgpd_consent:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="É obrigatório confirmar o consentimento LGPD do titular.",
        )
    normalized_email = payload.email.lower()
    existing = (
        db.execute(select(UserModel).where(UserModel.email == normalized_email)).scalars().first()
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Já existe um usuário cadastrado com este e-mail.",
        )

    now = datetime.now(UTC)
    new_user = UserModel(
        id=uuid4(),
        name=payload.name,
        email=normalized_email,
        password_hash=password_hasher.hash(payload.password),
        role=payload.role,
        lgpd_consent_at=now,
        created_at=now,
    )
    db.add(new_user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Já existe um usuário cadastrado com este e-mail.",
        ) from exc
    return AdminUserItem(
        id=new_user.id,
        name=new_user.name,
        email=new_user.email,
        role=new_user.role,
        created_at=new_user.created_at,
    )


@router.patch("/users/{user_id}", response_model=AdminUserItem)
def update_user_by_admin(
    user_id: UUID,
    payload: AdminUserUpdateBody,
    _admin_id: Annotated[UUID, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db_session)],
    password_hasher: Annotated[PasswordHasherPort, Depends(get_password_hasher)],
) -> AdminUserItem:
    user = db.get(UserModel, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuário não encontrado.")
    if payload.email is not None:
        normalized_email = payload.email.lower()
        if normalized_email != user.email:
            existing = (
                db.execute(select(UserModel).where(UserModel.email == normalized_email))
                .scalars()
                .first()
            )
            if existing is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Já existe um usuário cadastrado com este e-mail.",
                )
            user.email = normalized_email
    if payload.name is not None:
        user.name = payload.name
    if payload.role is not None:
        if user.role == "admin" and payload.role != "admin":
            admin_ids = db.execute(
                select(UserModel.id).where(UserModel.role == "admin").with_for_update()
            ).all()
            if len(admin_ids) <= 1:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Não é possível rebaixar o único administrador do sistema.",
                )
        user.role = payload.role
    if payload.password is not None:
        user.password_hash = password_hasher.hash(payload.password)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Já existe um usuário cadastrado com este e-mail.",
        ) from exc
    return AdminUserItem(
        id=user.id,
        name=user.name,
        email=user.email,
        role=user.role,
        created_at=user.created_at,
    )


@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user_by_admin(
    user_id: UUID,
    admin_id: Annotated[UUID, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db_session)],
) -> None:
    if user_id == admin_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Não é possível excluir a própria conta de administrador.",
        )
    user = db.get(UserModel, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuário não encontrado.")
    if user.role == "admin":
        admin_ids = db.execute(
            select(UserModel.id).where(UserModel.role == "admin").with_for_update()
        ).all()
        if len(admin_ids) <= 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Não é possível excluir o único administrador do sistema.",
            )
    db.delete(user)
    db.commit()
