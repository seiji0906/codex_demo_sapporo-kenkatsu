"""Admin endpoints for event management."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api import get_current_user, get_db_session
from backend.app.models import Event, Organizer, User
from backend.app.schemas import (
    EventCreateRequest,
    EventListResponse,
    EventPublishRequest,
    EventRead,
    EventUpdateRequest,
)
from backend.app.services import record_audit_log

router = APIRouter()


def ensure_admin(user: User) -> None:
    if user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin role required.")


async def _get_event(session: AsyncSession, event_id: int) -> Event:
    result = await session.execute(select(Event).where(Event.id == event_id))
    event = result.scalar_one_or_none()
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    return event


@router.get("/events", response_model=EventListResponse, summary="イベント一覧（管理）")
async def list_events(
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> EventListResponse:
    ensure_admin(current_user)
    result = await session.execute(select(Event).order_by(Event.start_at))
    events = result.scalars().all()
    return EventListResponse(items=[EventRead.model_validate(event) for event in events])


@router.post(
    "/events",
    response_model=EventRead,
    status_code=status.HTTP_201_CREATED,
    summary="イベント作成",
)
async def create_event(
    payload: EventCreateRequest,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> EventRead:
    ensure_admin(current_user)
    organizer = await session.get(Organizer, payload.organizer_id)
    if organizer is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Organizer not found")

    event = Event(
        organizer_id=payload.organizer_id,
        title=payload.title,
        description=payload.description,
        category=payload.category,
        location=payload.location,
        start_at=payload.start_at,
        end_at=payload.end_at,
        capacity=payload.capacity,
        status="draft",
        is_published=False,
    )
    session.add(event)
    await session.flush()
    await record_audit_log(
        session,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="create_event",
        resource="events",
        resource_id=event.id,
        payload=payload.model_dump(exclude_none=True),
    )
    await session.commit()
    return EventRead.model_validate(event)


@router.put("/events/{event_id}", response_model=EventRead, summary="イベント更新")
async def update_event(
    event_id: int,
    payload: EventUpdateRequest,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> EventRead:
    ensure_admin(current_user)
    event = await _get_event(session, event_id)

    updates = payload.model_dump(exclude_none=True)
    for field, value in updates.items():
        setattr(event, field, value)
    event.updated_at = datetime.now(timezone.utc)

    await record_audit_log(
        session,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="update_event",
        resource="events",
        resource_id=event_id,
        payload=updates,
    )
    await session.commit()
    await session.refresh(event)
    return EventRead.model_validate(event)


@router.post("/events/{event_id}/publish", response_model=EventRead, summary="イベント公開設定")
async def publish_event(
    event_id: int,
    payload: EventPublishRequest,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> EventRead:
    ensure_admin(current_user)
    event = await _get_event(session, event_id)
    event.is_published = payload.publish
    event.status = "published" if payload.publish else "draft"

    await record_audit_log(
        session,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="publish_event",
        resource="events",
        resource_id=event_id,
        payload={"publish": payload.publish},
    )
    await session.commit()
    await session.refresh(event)
    return EventRead.model_validate(event)
