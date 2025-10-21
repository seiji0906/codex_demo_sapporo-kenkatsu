"""Point management utilities."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models import PointExchangeRequest, PointLedger


async def grant_points(
    session: AsyncSession,
    *,
    user_id: int,
    delta: int,
    reason: str,
    source: str,
    granted_by: int | None = None,
    expires_at: datetime | None = None,
) -> PointLedger:
    """Insert a point ledger entry."""
    entry = PointLedger(
        user_id=user_id,
        delta=delta,
        reason=reason,
        source=source,
        granted_by=granted_by,
        expires_at=expires_at,
    )
    session.add(entry)
    await session.flush()
    return entry


async def get_balance(session: AsyncSession, user_id: int) -> int:
    """Return the current point balance from view."""
    result = await session.execute(
        text("SELECT balance FROM point_balances WHERE user_id = :user_id"),
        {"user_id": user_id},
    )
    row = result.first()
    return int(row.balance) if row and row.balance is not None else 0


async def request_exchange(
    session: AsyncSession,
    *,
    user_id: int,
    points: int,
    reward_type: str,
) -> PointExchangeRequest:
    """Create a point exchange request."""
    request = PointExchangeRequest(
        user_id=user_id,
        request_points=points,
        reward_type=reward_type,
        status="pending",
    )
    session.add(request)
    await session.flush()
    return request


async def update_exchange_status(
    session: AsyncSession,
    *,
    exchange_id: int,
    status: str,
    processed_by: int | None = None,
) -> PointExchangeRequest | None:
    """Update the status of an exchange request."""
    result = await session.execute(
        select(PointExchangeRequest).where(PointExchangeRequest.id == exchange_id)
    )
    request = result.scalar_one_or_none()
    if request is None:
        return None
    request.status = status
    request.processed_by = processed_by
    request.processed_at = datetime.now(timezone.utc)
    await session.flush()
    return request


async def expire_points(session: AsyncSession) -> int:
    """Expire points that passed their expiration date."""
    now = datetime.now(timezone.utc)
    result = await session.execute(
        select(PointLedger).where(
            PointLedger.delta > 0,
            PointLedger.expires_at.is_not(None),
            PointLedger.expires_at < now,
        )
    )
    expired_entries = result.scalars().all()
    count = 0
    for entry in expired_entries:
        await grant_points(
            session,
            user_id=entry.user_id,
            delta=-entry.delta,
            reason="Expired points",
            source="expire",
            granted_by=None,
        )
        entry.expires_at = None
        count += 1
    if count:
        await session.flush()
    return count
