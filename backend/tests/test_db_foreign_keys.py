from __future__ import annotations

import pytest
from sqlalchemy import text

from backend.app.db import async_engine, create_sync_engine


@pytest.mark.asyncio
async def test_async_engine_enables_foreign_keys() -> None:
    async with async_engine.connect() as connection:
        result = await connection.execute(text("PRAGMA foreign_keys"))
        assert result.scalar() == 1


def test_sync_engine_enables_foreign_keys() -> None:
    engine = create_sync_engine()
    with engine.connect() as connection:
        result = connection.execute(text("PRAGMA foreign_keys"))
        assert result.scalar() == 1
