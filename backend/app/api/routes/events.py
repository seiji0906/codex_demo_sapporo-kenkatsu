"""User-facing event endpoints."""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api import get_current_user, get_db_session
from backend.app.models import Event, EventAttendance, User
from backend.app.schemas import (
    EventAttendanceResponse,
    EventListResponse,
    EventRead,
)
from backend.app.services import grant_points, record_audit_log

router = APIRouter()


@router.get("/events", response_model=EventListResponse, summary="公開イベント一覧")
async def list_published_events(
    session: AsyncSession = Depends(get_db_session),
) -> EventListResponse:
    result = await session.execute(
        select(Event).where(Event.is_published.is_(True)).order_by(Event.start_at)
    )
    events = result.scalars().all()
    return EventListResponse(items=[EventRead.model_validate(event) for event in events])


@router.get("/events/{event_id}", response_model=EventRead, summary="イベント詳細")
async def get_event(event_id: int, session: AsyncSession = Depends(get_db_session)) -> EventRead:
    result = await session.execute(select(Event).where(Event.id == event_id))
    event = result.scalar_one_or_none()
    if event is None or (not event.is_published):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    return EventRead.model_validate(event)


@router.post(
    "/events/{event_id}/register",
    response_model=EventAttendanceResponse,
    summary="イベント参加登録",
)
async def register_event(
    event_id: int,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> EventAttendanceResponse:
    result = await session.execute(select(Event).where(Event.id == event_id))
    event = result.scalar_one_or_none()
    if event is None or not event.is_published:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")

    attendance_result = await session.execute(
        select(EventAttendance).where(
            EventAttendance.event_id == event_id,
            EventAttendance.user_id == current_user.id,
        )
    )
    attendance = attendance_result.scalar_one_or_none()
    if attendance is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Already registered")

    attendance = EventAttendance(
        event_id=event_id,
        user_id=current_user.id,
        attendance_source="self",
        points_granted=200,
    )
    session.add(attendance)
    await grant_points(
        session,
        user_id=current_user.id,
        delta=200,
        reason=f"Event participation: {event.title}",
        source="event",
        granted_by=event.organizer_id,
    )
    await record_audit_log(
        session,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="event_register",
        resource="events",
        resource_id=event_id,
        payload={"points_granted": 200},
    )
    await session.commit()
    return EventAttendanceResponse(
        event_id=event_id,
        user_id=current_user.id,
        points_granted=attendance.points_granted,
        attended_at=attendance.attended_at,
    )


@router.get(
    "/events/{event_id}/registration",
    response_model=EventAttendanceResponse,
    summary="イベント参加登録状況の取得",
)
async def get_event_registration(
    event_id: int,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> EventAttendanceResponse:
    event_result = await session.execute(select(Event).where(Event.id == event_id))
    event = event_result.scalar_one_or_none()
    if event is None or not event.is_published:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")

    attendance_result = await session.execute(
        select(EventAttendance).where(
            EventAttendance.event_id == event_id,
            EventAttendance.user_id == current_user.id,
        )
    )
    attendance = attendance_result.scalar_one_or_none()
    if attendance is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Registration not found",
        )

    return EventAttendanceResponse(
        event_id=attendance.event_id,
        user_id=attendance.user_id,
        points_granted=attendance.points_granted,
        attended_at=attendance.attended_at,
    )
