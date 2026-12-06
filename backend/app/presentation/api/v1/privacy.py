from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.application.ports.auth_ports import AuditLogPort, UserRepositoryPort
from app.application.use_cases.auth_lgpd import DeleteUserAccountUseCase, ExportUserDataUseCase
from app.domain.user import UserNotFoundError
from app.presentation.api.v1.dependencies import (
    get_audit_repo,
    get_current_user_id,
    get_user_repo,
)

router = APIRouter(prefix="/api/v1/privacy", tags=["LGPD / Privacidade"])


@router.get("/export", summary="Exporta dados pessoais e histórico LGPD do titular")
def export_my_data(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    user_repo: Annotated[UserRepositoryPort, Depends(get_user_repo)],
    audit_repo: Annotated[AuditLogPort, Depends(get_audit_repo)],
) -> dict:
    use_case = ExportUserDataUseCase(user_repo=user_repo, audit_repo=audit_repo)
    try:
        return use_case.execute(user_id=user_id)
    except UserNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.delete(
    "/account",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Exclui conta e dados pessoais do titular (LGPD)",
)
def delete_my_account(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    user_repo: Annotated[UserRepositoryPort, Depends(get_user_repo)],
    audit_repo: Annotated[AuditLogPort, Depends(get_audit_repo)],
) -> Response:
    use_case = DeleteUserAccountUseCase(user_repo=user_repo, audit_repo=audit_repo)
    try:
        use_case.execute(user_id=user_id)
    except UserNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
