"""Data access layer for user entities."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models import User


class UserRepository:
    """Provide database operations for `User`."""

    async def get_by_kkp_id(self, session: AsyncSession, kkp_id: str) -> User | None:
        result = await session.execute(
            select(User).options(selectinload(User.profile)).where(User.kkp_id == kkp_id)
        )
        return result.scalar_one_or_none()

    async def get_by_id(self, session: AsyncSession, user_id: int) -> User | None:
        result = await session.execute(
            select(User).options(selectinload(User.profile)).where(User.id == user_id)
        )
        return result.scalar_one_or_none()
