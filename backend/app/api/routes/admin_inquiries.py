"""Admin inquiry management endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api import get_current_user, get_db_session
from backend.app.models import Inquiry, User
from backend.app.schemas import InquiryListResponse, InquiryRead, InquiryUpdateRequest
from backend.app.services import record_audit_log

router = APIRouter()


def ensure_admin(user: User) -> None:
    if user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin role required.")


@router.get("/inquiries", response_model=InquiryListResponse, summary="問い合わせ一覧")
async def list_inquiries(
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> InquiryListResponse:
    ensure_admin(current_user)
    result = await session.execute(select(Inquiry).order_by(Inquiry.created_at.desc()))
    items = result.scalars().all()
    return InquiryListResponse(items=[InquiryRead.model_validate(item) for item in items])


@router.patch("/inquiries/{inquiry_id}", response_model=InquiryRead, summary="問い合わせ対応更新")
async def update_inquiry(
    inquiry_id: int,
    payload: InquiryUpdateRequest,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> InquiryRead:
    ensure_admin(current_user)
    result = await session.execute(select(Inquiry).where(Inquiry.id == inquiry_id))
    inquiry = result.scalar_one_or_none()
    if inquiry is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inquiry not found")

    updates = payload.model_dump(exclude_none=True)
    for field, value in updates.items():
        setattr(inquiry, field, value)

    await record_audit_log(
        session,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="update_inquiry",
        resource="inquiries",
        resource_id=inquiry_id,
        payload=updates or None,
    )
    await session.commit()
    await session.refresh(inquiry)
    return InquiryRead.model_validate(inquiry)
