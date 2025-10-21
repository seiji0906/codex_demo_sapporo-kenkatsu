"""Authentication-related routes."""

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api import (
    AuthenticatedSession,
    get_auth_service,
    get_authenticated_session,
    get_current_user,
    get_db_session,
)
from backend.app.models import User
from backend.app.schemas import TokenRequest, TokenResponse, UserRead
from backend.app.services.auth import AuthService, AuthenticationError, InactiveUserError

router = APIRouter()


@router.post("/token", response_model=TokenResponse, summary="JWT を発行する")
async def issue_token(
    payload: TokenRequest,
    session: AsyncSession = Depends(get_db_session),
    auth_service: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    """Validate credentials and return an access token."""
    try:
        result = await auth_service.authenticate(
            session,
            kkp_id=payload.kkp_id,
            password=payload.password,
        )
    except AuthenticationError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    except InactiveUserError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc

    return TokenResponse(access_token=result.token, expires_at=result.expires_at)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, summary="現在のトークンを失効させる")
async def logout(
    auth_session: AuthenticatedSession = Depends(get_authenticated_session),
    session: AsyncSession = Depends(get_db_session),
    auth_service: AuthService = Depends(get_auth_service),
) -> Response:
    """Revoke the bearer token used for this request."""
    await auth_service.revoke_token(
        session,
        auth_session.token_record.token_id,
        reason="User logout",
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me", response_model=UserRead, summary="自分自身のユーザ情報を取得する")
async def read_me(
    current_user: User = Depends(get_current_user),
) -> UserRead:
    """Return the authenticated user's profile."""
    return UserRead.model_validate(current_user)
