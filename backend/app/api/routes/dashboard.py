"""Dashboard summary endpoints."""

from datetime import date, datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from fastapi import APIRouter, Depends

from backend.app.api import get_current_user, get_db_session
from backend.app.models import (
    Event,
    NotificationReceipt,
    PointExchangeRequest,
    StepSummary,
)
from backend.app.schemas import DashboardSummary, UpcomingEvent, WeeklyStep
from backend.app.services import get_balance

router = APIRouter()


@router.get("/summary", response_model=DashboardSummary, summary="ダッシュボード集計")
async def get_dashboard_summary(
    session: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
) -> DashboardSummary:
    today = date.today()
    start_date = today - timedelta(days=6)

    steps_result = await session.execute(
        select(StepSummary.measurement_date, StepSummary.steps)
        .where(
            StepSummary.user_id == current_user.id,
            StepSummary.measurement_date >= start_date,
            StepSummary.measurement_date <= today,
        )
    )
    steps_map = {row.measurement_date: row.steps for row in steps_result}
    weekly_steps = [
        WeeklyStep(date=current_date, steps=steps_map.get(current_date, 0))
        for current_date in (start_date + timedelta(days=offset) for offset in range(7))
    ]
    steps_today = steps_map.get(today, 0)

    balance = await get_balance(session, current_user.id)

    pending_exchange = await session.execute(
        select(func.count(PointExchangeRequest.id)).where(
            PointExchangeRequest.user_id == current_user.id,
            PointExchangeRequest.status == "pending",
        )
    )
    pending_count = int(pending_exchange.scalar() or 0)

    unread_result = await session.execute(
        select(func.count(NotificationReceipt.id)).where(
            NotificationReceipt.user_id == current_user.id,
            NotificationReceipt.opened_at.is_(None),
        )
    )
    unread_notifications = int(unread_result.scalar() or 0)

    now = datetime.now(timezone.utc)
    events_result = await session.execute(
        select(Event)
        .where(Event.is_published.is_(True), Event.start_at >= now)
        .order_by(Event.start_at.asc())
        .limit(5)
    )
    upcoming_events = [
        UpcomingEvent(
            id=event.id,
            name=event.title,
            scheduled_at=event.start_at,
            location=event.location or "",
        )
        for event in events_result.scalars().all()
    ]

    return DashboardSummary(
        steps_today=steps_today,
        weekly_steps=weekly_steps,
        points_balance=balance,
        pending_exchange_requests=pending_count,
        unread_notifications=unread_notifications,
        upcoming_events=upcoming_events,
    )
