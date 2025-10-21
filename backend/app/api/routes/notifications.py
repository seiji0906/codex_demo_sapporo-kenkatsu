"""User notification feed endpoints."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api import get_current_user, get_db_session
from backend.app.models import Notification, NotificationReceipt, User
from backend.app.schemas import NotificationFeedItem, NotificationFeedResponse
from backend.app.services import record_audit_log

router = APIRouter()


@router.get("/notifications", response_model=NotificationFeedResponse, summary="通知一覧")
async def get_notifications(
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> NotificationFeedResponse:
    result = await session.execute(
        select(Notification, NotificationReceipt)
        .join(NotificationReceipt, NotificationReceipt.notification_id == Notification.id)
        .where(NotificationReceipt.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
    )
    items = []
    for notification, receipt in result.all():
        items.append(
            NotificationFeedItem(
                id=notification.id,
                title=notification.title,
                body=notification.body,
                delivered_at=receipt.delivered_at,
                opened_at=receipt.opened_at,
            )
        )
    return NotificationFeedResponse(items=items)


@router.post("/notifications/{notification_id}/open", status_code=status.HTTP_204_NO_CONTENT)
async def open_notification(
    notification_id: int,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> None:
    result = await session.execute(
        select(NotificationReceipt)
        .where(
            NotificationReceipt.notification_id == notification_id,
            NotificationReceipt.user_id == current_user.id,
        )
    )
    receipt = result.scalar_one_or_none()
    if receipt is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
    receipt.opened_at = datetime.now(timezone.utc)
    await record_audit_log(
        session,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="open_notification",
        resource="notifications",
        resource_id=notification_id,
        payload=None,
    )
    await session.commit()
