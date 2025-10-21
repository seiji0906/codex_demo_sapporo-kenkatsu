"""Administrative user management endpoints."""

from datetime import date

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api import get_current_user, get_db_session
from backend.app.models import PointLedger, StepSummary, User, UserProfile
from backend.app.schemas import (
    UserImportResponse,
    UserListResponse,
    UserRead,
    UserSummary,
    UserUpdateRequest,
    UserWithdrawalRequest,
)
from backend.app.services import record_audit_log
from backend.app.services.user_import import UserImportService

router = APIRouter()


def ensure_admin(user: User) -> None:
    if user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin role required.")


@router.post("/users/import", response_model=UserImportResponse, summary="対象者CSVの取込")
async def import_users(
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> UserImportResponse:
    ensure_admin(current_user)
    contents = await file.read()
    service = UserImportService()
    try:
        summary = await service.import_csv(session, contents)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return UserImportResponse(
        total=summary.total,
        created=summary.created,
        updated=summary.updated,
        failed=summary.failed,
        results_csv=summary.as_csv(),
    )


@router.get("/users", response_model=UserListResponse, summary="対象者一覧の取得")
async def list_users(
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
    kkp_id: str | None = Query(default=None),
    name: str | None = Query(default=None),
    status_filter: str | None = Query(default=None),
) -> UserListResponse:
    ensure_admin(current_user)
    query = select(User).options(selectinload(User.profile)).order_by(User.created_at.desc())

    if kkp_id:
        query = query.where(User.kkp_id.like(f"%{kkp_id}%"))
    if name:
        query = query.where(User.full_name.like(f"%{name}%"))
    if status_filter:
        query = query.where(User.status == status_filter.upper())

    result = await session.execute(query)
    users = result.scalars().all()

    user_ids = [user.id for user in users]
    balances: dict[int, int] = {}
    recent_steps: dict[int, int] = {}

    if user_ids:
        balance_rows = await session.execute(
            select(
                PointLedger.user_id,
                func.coalesce(func.sum(PointLedger.delta), 0).label("balance"),
            )
            .where(PointLedger.user_id.in_(user_ids))
            .group_by(PointLedger.user_id)
        )
        balances = {row.user_id: int(row.balance) for row in balance_rows}

        steps_rows = await session.execute(
            select(StepSummary.user_id, StepSummary.measurement_date, StepSummary.steps)
            .where(StepSummary.user_id.in_(user_ids))
        )
        latest_by_user: dict[int, tuple[date, int]] = {}
        for user_id, measurement_date, steps in steps_rows:
            previous = latest_by_user.get(user_id)
            if previous is None or (measurement_date and measurement_date > previous[0]):
                latest_by_user[user_id] = (measurement_date, steps)
        recent_steps = {user_id: value[1] for user_id, value in latest_by_user.items()}

    summaries = [
        UserSummary(
            id=user.id,
            kkp_id=user.kkp_id,
            full_name=user.full_name,
            name_kana=user.name_kana,
            status=user.status,
            is_active=user.is_active,
            created_at=user.created_at,
            points_balance=balances.get(user.id, 0),
            recent_steps=recent_steps.get(user.id, 0),
        )
        for user in users
    ]
    return UserListResponse(total=len(summaries), items=summaries)


@router.get("/users/{kkp_id}", response_model=UserRead, summary="対象者詳細の取得")
async def read_user(
    kkp_id: str,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> UserRead:
    ensure_admin(current_user)
    result = await session.execute(
        select(User)
        .options(selectinload(User.profile))
        .where(User.kkp_id == kkp_id)
    )
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return UserRead.model_validate(user)


@router.patch("/users/{kkp_id}", response_model=UserRead, summary="対象者情報の更新")
async def update_user(
    kkp_id: str,
    payload: UserUpdateRequest,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> UserRead:
    ensure_admin(current_user)
    result = await session.execute(
        select(User)
        .options(selectinload(User.profile))
        .where(User.kkp_id == kkp_id)
    )
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    if payload.full_name is not None:
        user.full_name = payload.full_name
    if payload.name_kana is not None:
        user.name_kana = payload.name_kana
    if payload.birth_date is not None:
        user.birth_date = payload.birth_date
    if payload.gender is not None:
        user.gender = payload.gender
    if payload.address is not None:
        user.address = payload.address
    if payload.care_level is not None:
        user.care_level = payload.care_level
    if payload.status is not None:
        user.status = payload.status
        user.is_active = payload.status == "ACTIVE"

    profile = user.profile
    if profile is None:
        profile = UserProfile(user_id=user.id)
        session.add(profile)

    if payload.phone is not None:
        profile.phone = payload.phone
    if payload.email is not None:
        profile.email = payload.email
    if payload.segment_tags is not None:
        profile.segment_tags = payload.segment_tags

    await record_audit_log(
        session,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="update_user",
        resource="users",
        resource_id=kkp_id,
        payload=payload.model_dump(exclude_none=True),
    )
    await session.commit()
    await session.refresh(user)
    return UserRead.model_validate(user)


@router.post(
    "/users/{kkp_id}/withdraw",
    response_model=UserRead,
    summary="対象者を退会扱いにする",
)
async def withdraw_user(
    kkp_id: str,
    payload: UserWithdrawalRequest,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> UserRead:
    ensure_admin(current_user)
    result = await session.execute(
        select(User).options(selectinload(User.profile)).where(User.kkp_id == kkp_id)
    )
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    user.status = "WITHDRAWN"
    user.is_active = False
    await record_audit_log(
        session,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="withdraw_user",
        resource="users",
        resource_id=kkp_id,
        payload={"reason": payload.reason} if payload.reason else None,
    )
    await session.commit()
    await session.refresh(user)
    return UserRead.model_validate(user)
