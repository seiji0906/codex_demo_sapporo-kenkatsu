"""Admin notification endpoints."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api import get_current_user, get_db_session
from backend.app.models import Notification, NotificationReceipt, User, UserProfile
from backend.app.schemas import NotificationCreateRequest, NotificationListResponse, NotificationRead
from backend.app.services import record_audit_log

router = APIRouter()


def ensure_admin(user: User) -> None:
    if user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin role required.")


@router.get("/notifications", response_model=NotificationListResponse, summary="通知一覧（管理）")
async def list_notifications(
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> NotificationListResponse:
    ensure_admin(current_user)
    result = await session.execute(select(Notification).order_by(Notification.created_at.desc()))
    notifications = result.scalars().all()
    return NotificationListResponse(items=[NotificationRead.model_validate(n) for n in notifications])


@router.post(
    "/notifications",
    response_model=NotificationRead,
    status_code=status.HTTP_201_CREATED,
    summary="通知作成",
)
async def create_notification(
    payload: NotificationCreateRequest,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> NotificationRead:
    ensure_admin(current_user)
    notification = Notification(
        title=payload.title,
        body=payload.body,
        segment_query={"tags": payload.segment_tags} if payload.segment_tags else None,
        scheduled_at=payload.scheduled_at,
        status="sent" if not payload.scheduled_at else "scheduled",
        created_by=current_user.id,
    )
    session.add(notification)
    await session.flush()

    users_query = select(User).options(selectinload(User.profile))
    if payload.segment_tags:
        users_query = users_query.join(UserProfile).where(UserProfile.segment_tags.is_not(None))
    result = await session.execute(users_query)
    potential_users = result.scalars().all()
    target_users: list[User] = []
    for user in potential_users:
        profile_tags = (user.profile.segment_tags or []) if user.profile else []
        if not payload.segment_tags or any(tag in profile_tags for tag in payload.segment_tags):
            target_users.append(user)
    for user in target_users:
        session.add(
            NotificationReceipt(
                notification_id=notification.id,
                user_id=user.id,
                delivered_at=datetime.now(timezone.utc),
            )
        )

    await record_audit_log(
        session,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="create_notification",
        resource="notifications",
        resource_id=notification.id,
        payload=payload.model_dump(exclude_none=True),
    )
    await session.commit()
    return NotificationRead.model_validate(notification)
