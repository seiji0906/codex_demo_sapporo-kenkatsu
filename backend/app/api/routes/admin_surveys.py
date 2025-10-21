"""Admin survey management endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api import get_current_user, get_db_session
from backend.app.models import SurveyDefinition, User
from backend.app.schemas import (
    SurveyCreateRequest,
    SurveyListResponse,
    SurveyRead,
    SurveyUpdateRequest,
)
from backend.app.services import record_audit_log

router = APIRouter()


def ensure_admin(user: User) -> None:
    if user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin role required.")


@router.get("/surveys", response_model=SurveyListResponse, summary="アンケート一覧（管理）")
async def list_surveys(
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> SurveyListResponse:
    ensure_admin(current_user)
    result = await session.execute(select(SurveyDefinition).order_by(SurveyDefinition.created_at.desc()))
    items = result.scalars().all()
    return SurveyListResponse(items=[SurveyRead.model_validate(item) for item in items])


@router.post(
    "/surveys",
    response_model=SurveyRead,
    status_code=status.HTTP_201_CREATED,
    summary="アンケート作成",
)
async def create_survey(
    payload: SurveyCreateRequest,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> SurveyRead:
    ensure_admin(current_user)
    survey = SurveyDefinition(
        title=payload.title,
        description=payload.description,
        questions=payload.questions,
        reward_points=payload.reward_points,
        status=payload.status,
    )
    session.add(survey)
    await session.flush()
    await record_audit_log(
        session,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="create_survey",
        resource="surveys",
        resource_id=survey.id,
        payload=payload.model_dump(exclude_none=True),
    )
    await session.commit()
    return SurveyRead.model_validate(survey)


@router.patch("/surveys/{survey_id}", response_model=SurveyRead, summary="アンケート更新")
async def update_survey(
    survey_id: int,
    payload: SurveyUpdateRequest,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> SurveyRead:
    ensure_admin(current_user)
    result = await session.execute(select(SurveyDefinition).where(SurveyDefinition.id == survey_id))
    survey = result.scalar_one_or_none()
    if survey is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Survey not found")

    updates = payload.model_dump(exclude_none=True)
    for field, value in updates.items():
        setattr(survey, field, value)

    await record_audit_log(
        session,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="update_survey",
        resource="surveys",
        resource_id=survey_id,
        payload=updates,
    )
    await session.commit()
    await session.refresh(survey)
    return SurveyRead.model_validate(survey)
