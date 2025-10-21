"""User inquiry endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api import get_current_user, get_db_session
from backend.app.models import Inquiry, User
from backend.app.schemas import InquiryCreateRequest, InquiryRead
from backend.app.services import record_audit_log

router = APIRouter()


@router.post("/inquiries", response_model=InquiryRead, status_code=status.HTTP_201_CREATED)
async def create_inquiry(
    payload: InquiryCreateRequest,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> InquiryRead:
    inquiry = Inquiry(
        user_id=current_user.id,
        channel=payload.channel,
        subject=payload.subject,
        message=payload.message,
        status="open",
    )
    session.add(inquiry)
    await session.flush()
    await record_audit_log(
        session,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="create_inquiry",
        resource="inquiries",
        resource_id=inquiry.id,
        payload=payload.model_dump(),
    )
    await session.commit()
    return InquiryRead.model_validate(inquiry)
