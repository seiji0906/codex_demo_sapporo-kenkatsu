"""Database engine and session utilities."""

from __future__ import annotations

from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager, contextmanager

from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import Session, sessionmaker

from backend.app.core.config import get_settings


def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
    """
    Ensure SQLite enforces foreign keys.

    The DB-API connection object can be either `sqlite3.Connection` or an async
    proxy from `aiosqlite`. Both expose a cursor API, so we reuse the same hook.
    """
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys=ON")
    finally:
        cursor.close()


def configure_sqlite_foreign_keys(engine: Engine | AsyncEngine) -> None:
    """Attach PRAGMA foreign key enforcement for SQLite engines."""
    if isinstance(engine, AsyncEngine):
        if engine.dialect.name != "sqlite":
            return
        event.listen(engine.sync_engine, "connect", _enable_sqlite_foreign_keys)
    else:
        if engine.dialect.name != "sqlite":
            return
        event.listen(engine, "connect", _enable_sqlite_foreign_keys)


settings = get_settings()

async_engine: AsyncEngine = create_async_engine(
    settings.database_url,
    echo=False,
    pool_pre_ping=True,
)
configure_sqlite_foreign_keys(async_engine)

AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    expire_on_commit=False,
)


@asynccontextmanager
async def get_async_session() -> AsyncIterator[AsyncSession]:
    """Provide an async SQLAlchemy session with automatic cleanup."""
    session = AsyncSessionLocal()
    try:
        yield session
    finally:
        await session.close()


def create_sync_engine(**kwargs) -> Engine:
    """
    Helper to create a synchronous engine.

    Useful for scripts/tests that cannot rely on the global async engine.
    """
    from sqlalchemy import create_engine

    engine = create_engine(settings.sync_database_url, pool_pre_ping=True, **kwargs)
    configure_sqlite_foreign_keys(engine)
    return engine


sync_engine: Engine = create_sync_engine()

SessionLocal = sessionmaker(
    bind=sync_engine,
    expire_on_commit=False,
)


@contextmanager
def get_sync_session() -> Iterator[Session]:
    """Yield a synchronous SQLAlchemy session with proper teardown."""
    session: Session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
