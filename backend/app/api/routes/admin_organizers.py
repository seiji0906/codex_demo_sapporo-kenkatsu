"""Organizer management endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api import get_current_user, get_db_session
from backend.app.models import Organizer, User
from backend.app.schemas import (
    OrganizerCreateRequest,
    OrganizerListResponse,
    OrganizerRead,
    OrganizerUpdateRequest,
)
from backend.app.services import record_audit_log

router = APIRouter()


def ensure_admin(user: User) -> None:
    if user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin role required.")


@router.get("/organizers", response_model=OrganizerListResponse, summary="開催者一覧")
async def list_organizers(
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> OrganizerListResponse:
    ensure_admin(current_user)
    result = await session.execute(select(Organizer).order_by(Organizer.created_at.desc()))
    organizers = result.scalars().all()
    return OrganizerListResponse(items=[OrganizerRead.model_validate(org) for org in organizers])


@router.post("/organizers", response_model=OrganizerRead, summary="開催者の登録", status_code=status.HTTP_201_CREATED)
async def create_organizer(
    payload: OrganizerCreateRequest,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> OrganizerRead:
    ensure_admin(current_user)
    organizer = Organizer(
        name=payload.name,
        contact_name=payload.contact_name,
        contact_email=payload.contact_email,
        status=payload.status or "active",
    )
    session.add(organizer)
    await session.flush()
    await record_audit_log(
        session,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="create_organizer",
        resource="organizers",
        resource_id=organizer.id,
        payload=payload.model_dump(exclude_none=True),
    )
    await session.commit()
    return OrganizerRead.model_validate(organizer)


@router.patch("/organizers/{organizer_id}", response_model=OrganizerRead, summary="開催者の更新")
async def update_organizer(
    organizer_id: int,
    payload: OrganizerUpdateRequest,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> OrganizerRead:
    ensure_admin(current_user)
    result = await session.execute(select(Organizer).where(Organizer.id == organizer_id))
    organizer = result.scalar_one_or_none()
    if organizer is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organizer not found")

    updated_fields = {}
    if payload.name is not None:
        organizer.name = payload.name
        updated_fields["name"] = payload.name
    if payload.contact_name is not None:
        organizer.contact_name = payload.contact_name
        updated_fields["contact_name"] = payload.contact_name
    if payload.contact_email is not None:
        organizer.contact_email = payload.contact_email
        updated_fields["contact_email"] = payload.contact_email
    if payload.status is not None:
        organizer.status = payload.status
        updated_fields["status"] = payload.status

    await record_audit_log(
        session,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="update_organizer",
        resource="organizers",
        resource_id=organizer_id,
        payload=updated_fields or None,
    )
    await session.commit()
    await session.refresh(organizer)
    return OrganizerRead.model_validate(organizer)


@router.post(
    "/organizers/{organizer_id}/deactivate",
    response_model=OrganizerRead,
    summary="開催者を非活性化",
)
async def deactivate_organizer(
    organizer_id: int,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> OrganizerRead:
    ensure_admin(current_user)
    result = await session.execute(select(Organizer).where(Organizer.id == organizer_id))
    organizer = result.scalar_one_or_none()
    if organizer is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organizer not found")

    organizer.status = "inactive"
    await record_audit_log(
        session,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="deactivate_organizer",
        resource="organizers",
        resource_id=organizer_id,
        payload={"status": "inactive"},
    )
    await session.commit()
    await session.refresh(organizer)
    return OrganizerRead.model_validate(organizer)
