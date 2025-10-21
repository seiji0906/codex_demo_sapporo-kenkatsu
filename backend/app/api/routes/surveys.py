"""User survey endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api import get_current_user, get_db_session
from backend.app.models import SurveyDefinition, SurveyResponse, User
from backend.app.schemas import SurveyListResponse, SurveyRead, SurveyResponsePayload
from backend.app.services import grant_points, record_audit_log

router = APIRouter()


@router.get("/surveys", response_model=SurveyListResponse, summary="利用可能なアンケート一覧")
async def list_available_surveys(session: AsyncSession = Depends(get_db_session)) -> SurveyListResponse:
    result = await session.execute(select(SurveyDefinition).where(SurveyDefinition.status == "published"))
    items = result.scalars().all()
    return SurveyListResponse(items=[SurveyRead.model_validate(item) for item in items])


@router.post(
    "/surveys/{survey_id}/responses",
    status_code=status.HTTP_201_CREATED,
    summary="アンケート回答",
)
async def submit_survey_response(
    survey_id: int,
    payload: SurveyResponsePayload,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> None:
    survey = await session.get(SurveyDefinition, survey_id)
    if survey is None or survey.status != "published":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Survey not available")

    existing = await session.execute(
        select(SurveyResponse).where(
            SurveyResponse.survey_id == survey_id,
            SurveyResponse.user_id == current_user.id,
        )
    )
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Already responded")

    response = SurveyResponse(
        survey_id=survey_id,
        user_id=current_user.id,
        answers=payload.answers,
        reward_granted=False,
        points_awarded=0,
    )
    session.add(response)

    if survey.reward_points > 0:
        await grant_points(
            session,
            user_id=current_user.id,
            delta=survey.reward_points,
            reason=f"Survey response: {survey.title}",
            source="survey",
        )
        response.reward_granted = True
        response.points_awarded = survey.reward_points

    await record_audit_log(
        session,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="submit_survey",
        resource="surveys",
        resource_id=survey_id,
        payload=None,
    )
    await session.commit()
