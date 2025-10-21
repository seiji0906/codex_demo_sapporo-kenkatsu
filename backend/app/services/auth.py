"""Authentication service layer."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core import Settings, get_settings
from backend.app.core.security import (
    TokenPayload,
    create_access_token,
    decode_access_token,
    verify_password,
)
from backend.app.models import TokenBlacklist, User
from backend.app.repositories import TokenRepository, UserRepository


@dataclass(slots=True)
class AuthResult:
    user: User
    token: str
    token_id: str
    expires_at: datetime


class AuthenticationError(Exception):
    """Raised when credentials are invalid."""


class InactiveUserError(Exception):
    """Raised when the user is disabled."""


class TokenRevokedError(Exception):
    """Raised when the token has been revoked or expired."""


class AuthService:
    """Coordinate authentication workflows."""

    def __init__(
        self,
        settings: Settings | None = None,
        user_repo: UserRepository | None = None,
        token_repo: TokenRepository | None = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._user_repo = user_repo or UserRepository()
        self._token_repo = token_repo or TokenRepository()

    async def authenticate(
        self,
        session: AsyncSession,
        *,
        kkp_id: str,
        password: str,
    ) -> AuthResult:
        """Validate credentials and issue a JWT."""
        user = await self._user_repo.get_by_kkp_id(session, kkp_id)
        if user is None or not verify_password(password, user.password_hash):
            raise AuthenticationError("Invalid credentials.")

        if not user.is_active:
            raise InactiveUserError("User is inactive.")

        await self._token_repo.revoke_active_tokens_for_user(session, user.id)

        token_id = uuid4().hex
        expires_delta = timedelta(minutes=self._settings.jwt_expire_minutes)
        expires_at = datetime.now(timezone.utc) + expires_delta
        token = create_access_token(
            subject=str(user.id),
            token_id=token_id,
            expires_delta=expires_delta,
            extra_claims={"kkp_id": user.kkp_id, "role": user.role},
        )

        await self._token_repo.create(
            session,
            token_id=token_id,
            user_id=user.id,
            expires_at=expires_at,
        )
        await session.commit()

        return AuthResult(user=user, token=token, token_id=token_id, expires_at=expires_at)

    async def revoke_token(self, session: AsyncSession, token_id: str, *, reason: str | None = None) -> None:
        """Mark a token as revoked."""
        await self._token_repo.revoke_by_token_id(session, token_id, reason=reason)
        await session.commit()

    async def validate_token(
        self,
        session: AsyncSession,
        token: str,
    ) -> tuple[User, TokenBlacklist, TokenPayload]:
        """
        Decode a token and ensure it is still valid.

        Returns the associated user and token record if successful.
        """
        payload = decode_access_token(token)
        token_id = payload.token_id
        user_id = int(payload.subject)

        token_record = await self._token_repo.get_by_token_id(session, token_id)
        if token_record is None or token_record.user_id != user_id:
            raise TokenRevokedError("Token not recognised.")

        if token_record.revoked_at is not None:
            raise TokenRevokedError("Token revoked.")

        now = datetime.now(timezone.utc)
        token_expires_at = token_record.expires_at
        if token_expires_at.tzinfo is None:
            token_expires_at = token_expires_at.replace(tzinfo=timezone.utc)

        if token_expires_at < now:
            raise TokenRevokedError("Token expired.")

        user = await self._user_repo.get_by_id(session, user_id)
        if user is None:
            raise TokenRevokedError("User not found.")

        if not user.is_active:
            raise InactiveUserError("User is inactive.")

        return user, token_record, payload
