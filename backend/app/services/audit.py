"""Audit log utilities."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi.encoders import jsonable_encoder
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models import AuditLog


async def record_audit_log(
    session: AsyncSession,
    *,
    actor_id: int | None,
    actor_role: str | None,
    action: str,
    resource: str,
    resource_id: str | int | None,
    payload: dict[str, Any] | None = None,
) -> AuditLog:
    """Persist an audit log entry."""
    log = AuditLog(
        actor_id=actor_id,
        actor_role=actor_role,
        action=action,
        resource=resource,
        resource_id=str(resource_id) if resource_id is not None else None,
        payload=jsonable_encoder(payload) if payload is not None else None,
        created_at=datetime.now(timezone.utc),
    )
    session.add(log)
    await session.flush()
    return log
