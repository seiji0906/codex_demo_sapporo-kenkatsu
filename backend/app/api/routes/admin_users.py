"""Administrative user management endpoints."""

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api import get_current_user, get_db_session
from backend.app.models import User
from backend.app.schemas import UserImportResponse
from backend.app.services.user_import import UserImportService

router = APIRouter()


def ensure_admin(user: User) -> None:
    if user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin role required.")


@router.post("/users/import", response_model=UserImportResponse, summary="対象者CSVの取込")
async def import_users(
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> UserImportResponse:
    ensure_admin(current_user)
    contents = await file.read()
    service = UserImportService()
    try:
        summary = await service.import_csv(session, contents)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return UserImportResponse(
        total=summary.total,
        created=summary.created,
        updated=summary.updated,
        failed=summary.failed,
        results_csv=summary.as_csv(),
    )
