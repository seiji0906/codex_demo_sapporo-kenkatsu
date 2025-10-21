"""Token repository utilities."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models import TokenBlacklist


class TokenRepository:
    """Manage issued token records."""

    async def create(
        self,
        session: AsyncSession,
        *,
        token_id: str,
        user_id: int,
        expires_at: datetime,
    ) -> TokenBlacklist:
        record = TokenBlacklist(
            token_id=token_id,
            user_id=user_id,
            expires_at=expires_at,
        )
        session.add(record)
        await session.flush()
        return record

    async def revoke_by_token_id(
        self,
        session: AsyncSession,
        token_id: str,
        *,
        reason: str | None = None,
    ) -> None:
        await session.execute(
            update(TokenBlacklist)
            .where(TokenBlacklist.token_id == token_id, TokenBlacklist.revoked_at.is_(None))
            .values(revoked_at=datetime.now(timezone.utc), reason=reason),
        )

    async def revoke_active_tokens_for_user(self, session: AsyncSession, user_id: int) -> None:
        await session.execute(
            update(TokenBlacklist)
            .where(
                TokenBlacklist.user_id == user_id,
                TokenBlacklist.revoked_at.is_(None),
            )
            .values(revoked_at=datetime.now(timezone.utc), reason="Replaced by new token"),
        )

    async def get_by_token_id(
        self,
        session: AsyncSession,
        token_id: str,
    ) -> TokenBlacklist | None:
        result = await session.execute(
            select(TokenBlacklist).where(TokenBlacklist.token_id == token_id)
        )
        return result.scalar_one_or_none()
