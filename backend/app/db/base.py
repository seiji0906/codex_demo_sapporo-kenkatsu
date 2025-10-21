from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base declarative class for SQLAlchemy models."""

    pass


# Import models so that Alembic metadata is aware of them.
try:
    from backend.app import models  # noqa: F401
except ModuleNotFoundError:
    # During certain tooling (e.g. type checking) the import path may not resolve.
    pass
