"""Endpoints for step synchronization."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api import get_current_user, get_db_session
from backend.app.models import StepSummary, User
from backend.app.schemas import StepSyncRequest, StepSyncResponse
from backend.app.services import grant_points, record_audit_log

router = APIRouter()


@router.post("/steps/sync", response_model=StepSyncResponse, summary="歩数データ連携")
async def sync_steps(
    payload: StepSyncRequest,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> StepSyncResponse:
    result = await session.execute(
        select(StepSummary).where(
            StepSummary.user_id == current_user.id,
            StepSummary.measurement_date == payload.measurement_date,
        )
    )
    summary = result.scalar_one_or_none()
    created = False
    if summary is None:
        summary = StepSummary(
            user_id=current_user.id,
            measurement_date=payload.measurement_date,
            steps=payload.steps,
        )
        session.add(summary)
        created = True
    else:
        summary.steps = payload.steps
        summary.synced_at = datetime.now(timezone.utc)

    points_awarded = calculate_step_points(payload.steps)
    summary.points_granted = points_awarded

    if points_awarded > 0:
        await grant_points(
            session,
            user_id=current_user.id,
            delta=points_awarded,
            reason="Daily steps",
            source="steps",
            granted_by=None,
        )

    await record_audit_log(
        session,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="sync_steps",
        resource="steps",
        resource_id=current_user.id,
        payload={"measurement_date": str(payload.measurement_date), "steps": payload.steps},
    )
    await session.commit()

    return StepSyncResponse(
        measurement_date=payload.measurement_date,
        steps=payload.steps,
        points_awarded=points_awarded,
    )


def calculate_step_points(steps: int) -> int:
    if steps >= 10000:
        return 30
    if steps >= 8000:
        return 20
    if steps >= 5000:
        return 10
    return 0
