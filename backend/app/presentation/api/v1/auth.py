from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field, field_validator

from app.application.ports.auth_ports import (
    AuditLogPort,
    PasswordHasherPort,
    TokenServicePort,
    UserRepositoryPort,
)
from app.application.use_cases.auth_lgpd import (
    GetProfileUseCase,
    LoginUserUseCase,
    RegisterUserUseCase,
    UpdateProfileUseCase,
)
from app.domain.user import (
    ConsentRequiredError,
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
    InvalidUserNameError,
    UserNotFoundError,
)
from app.presentation.api.v1.dependencies import (
    get_audit_repo,
    get_current_user_id,
    get_password_hasher,
    get_token_service,
    get_user_repo,
)

router = APIRouter(prefix="/api/v1/auth", tags=["Auth"])


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    lgpd_consent: bool


class RegisterResponse(BaseModel):
    id: UUID
    name: str
    email: EmailStr
    role: str = "user"
    lgpd_consent_at: datetime | None = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ProfileUpdateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=150)

    @field_validator("name")
    @classmethod
    def validate_trimmed_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Nome deve ter ao menos 2 caracteres.")
        return cleaned


@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Cadastro de usuário com consentimento LGPD",
)
def register(
    payload: RegisterRequest,
    user_repo: Annotated[UserRepositoryPort, Depends(get_user_repo)],
    audit_repo: Annotated[AuditLogPort, Depends(get_audit_repo)],
    password_hasher: Annotated[PasswordHasherPort, Depends(get_password_hasher)],
) -> RegisterResponse:
    use_case = RegisterUserUseCase(
        user_repo=user_repo,
        audit_repo=audit_repo,
        password_hasher=password_hasher,
    )
    try:
        user = use_case.execute(
            name=payload.name,
            email=str(payload.email),
            password=payload.password,
            lgpd_consent=payload.lgpd_consent,
        )
    except ConsentRequiredError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc
    except EmailAlreadyRegisteredError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    return RegisterResponse(
        id=user.id,
        name=user.name,
        email=user.email,
        role=user.role,
        lgpd_consent_at=user.lgpd_consent_at,
    )


@router.post("/login", response_model=TokenResponse, summary="Autenticação JWT")
def login(
    payload: LoginRequest,
    user_repo: Annotated[UserRepositoryPort, Depends(get_user_repo)],
    audit_repo: Annotated[AuditLogPort, Depends(get_audit_repo)],
    password_hasher: Annotated[PasswordHasherPort, Depends(get_password_hasher)],
    token_service: Annotated[TokenServicePort, Depends(get_token_service)],
) -> TokenResponse:
    use_case = LoginUserUseCase(
        user_repo=user_repo,
        audit_repo=audit_repo,
        password_hasher=password_hasher,
        token_service=token_service,
    )
    try:
        token = use_case.execute(email=str(payload.email), password=payload.password)
    except InvalidCredentialsError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc

    return TokenResponse(access_token=token.access_token, token_type=token.token_type)


@router.get("/me", response_model=RegisterResponse, summary="Dados do usuário autenticado")
def get_me(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    user_repo: Annotated[UserRepositoryPort, Depends(get_user_repo)],
) -> RegisterResponse:
    try:
        user = GetProfileUseCase(user_repo=user_repo).execute(user_id=user_id)
    except UserNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return RegisterResponse(
        id=user.id,
        name=user.name,
        email=user.email,
        role=user.role,
        lgpd_consent_at=user.lgpd_consent_at,
    )


@router.patch("/me", response_model=RegisterResponse, summary="Atualiza perfil do usuário")
def update_me(
    payload: ProfileUpdateRequest,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    user_repo: Annotated[UserRepositoryPort, Depends(get_user_repo)],
    audit_repo: Annotated[AuditLogPort, Depends(get_audit_repo)],
) -> RegisterResponse:
    try:
        user = UpdateProfileUseCase(user_repo=user_repo, audit_repo=audit_repo).execute(
            user_id=user_id, name=payload.name
        )
    except InvalidUserNameError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
        ) from exc
    except UserNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return RegisterResponse(
        id=user.id,
        name=user.name,
        email=user.email,
        role=user.role,
        lgpd_consent_at=user.lgpd_consent_at,
    )
