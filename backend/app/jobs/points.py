"""Background jobs for point management."""

from __future__ import annotations

from datetime import datetime, timezone

from backend.app.db import get_async_session
from backend.app.services import expire_points


async def expire_points_job() -> None:
    async with get_async_session() as session:
        expired = await expire_points(session)
        if expired:
            await session.commit()
        else:
            await session.rollback()
