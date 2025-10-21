"""Common dependency utilities for API routers."""

from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import dataclass

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core import Settings, get_settings
from backend.app.core.security import AuthenticationFailed, TokenPayload
from backend.app.db import get_async_session
from backend.app.models import TokenBlacklist, User
from backend.app.services.auth import (
    AuthService,
    InactiveUserError,
    TokenRevokedError,
)

settings = get_settings()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.api_prefix}/auth/token")


def get_app_settings() -> Settings:
    """Provide application settings as a dependency."""
    return settings


async def get_db_session() -> AsyncIterator[AsyncSession]:
    """Yield an async SQLAlchemy session with automatic teardown."""
    async with get_async_session() as session:
        yield session


def get_auth_service() -> AuthService:
    """Provide an `AuthService` instance."""
    return AuthService(settings=settings)


@dataclass(slots=True)
class AuthenticatedSession:
    """Holds request-scoped authentication metadata."""

    user: User
    token_record: TokenBlacklist
    payload: TokenPayload
    raw_token: str


async def get_authenticated_session(
    token: str = Depends(oauth2_scheme),
    session: AsyncSession = Depends(get_db_session),
    auth_service: AuthService = Depends(get_auth_service),
) -> AuthenticatedSession:
    """Decode and validate the bearer token."""
    try:
        user, token_record, payload = await auth_service.validate_token(session, token)
    except (AuthenticationFailed, TokenRevokedError, InactiveUserError) as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc

    return AuthenticatedSession(
        user=user,
        token_record=token_record,
        payload=payload,
        raw_token=token,
    )


async def get_current_user(
    auth_session: AuthenticatedSession = Depends(get_authenticated_session),
) -> User:
    """Return the current authenticated user."""
    return auth_session.user
