"""Point management endpoints."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api import get_current_user, get_db_session
from backend.app.models import PointExchangeRequest, PointLedger, User
from backend.app.schemas import (
    PointBalanceResponse,
    PointExchangeRequestPayload,
    PointExchangeResponse,
    PointGrantRequest,
    PointGrantResponse,
)
from backend.app.services import (
    grant_points,
    record_audit_log,
    request_exchange,
    update_exchange_status,
    get_balance,
)

router = APIRouter()


def ensure_admin(user: User) -> None:
    if user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin role required.")


@router.post(
    "/admin/users/{kkp_id}/points/grant",
    response_model=PointGrantResponse,
    summary="ポイント付与",
)
async def grant_points_to_user(
    kkp_id: str,
    payload: PointGrantRequest,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> PointGrantResponse:
    ensure_admin(current_user)
    result = await session.execute(select(User).where(User.kkp_id == kkp_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    entry = await grant_points(
        session,
        user_id=user.id,
        delta=payload.points,
        reason=payload.reason,
        source="admin",
        granted_by=current_user.id,
        expires_at=payload.expires_at,
    )
    await record_audit_log(
        session,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="grant_points",
        resource="points",
        resource_id=user.kkp_id,
        payload=payload.model_dump(exclude_none=True),
    )
    await session.commit()
    return PointGrantResponse(
        user_id=user.id,
        delta=entry.delta,
        reason=entry.reason,
        source=entry.source,
        created_at=entry.created_at,
    )


@router.get("/users/me/points/balance", response_model=PointBalanceResponse, summary="ポイント残高")
async def get_point_balance(
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> PointBalanceResponse:
    balance = await get_balance(session, current_user.id)
    return PointBalanceResponse(balance=balance)


@router.post(
    "/users/me/points/exchange",
    response_model=PointExchangeResponse,
    status_code=status.HTTP_201_CREATED,
    summary="ポイント交換申請",
)
async def request_point_exchange(
    payload: PointExchangeRequestPayload,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> PointExchangeResponse:
    balance = await get_balance(session, current_user.id)
    if payload.points <= 0 or payload.points > balance:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Insufficient balance")

    request = await request_exchange(
        session,
        user_id=current_user.id,
        points=payload.points,
        reward_type=payload.reward_type,
    )
    await record_audit_log(
        session,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="request_exchange",
        resource="point_exchange",
        resource_id=request.id,
        payload=payload.model_dump(),
    )
    await session.commit()
    return PointExchangeResponse.model_validate(request)


@router.post(
    "/admin/points/exchange/{exchange_id}/approve",
    response_model=PointExchangeResponse,
    summary="交換申請の承認",
)
async def approve_exchange(
    exchange_id: int,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> PointExchangeResponse:
    ensure_admin(current_user)
    request = await update_exchange_status(
        session,
        exchange_id=exchange_id,
        status="approved",
        processed_by=current_user.id,
    )
    if request is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Exchange not found")

    await record_audit_log(
        session,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="approve_exchange",
        resource="point_exchange",
        resource_id=exchange_id,
        payload={"status": "approved"},
    )
    await session.commit()
    return PointExchangeResponse.model_validate(request)


@router.post(
    "/admin/points/exchange/{exchange_id}/reject",
    response_model=PointExchangeResponse,
    summary="交換申請の却下",
)
async def reject_exchange(
    exchange_id: int,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> PointExchangeResponse:
    ensure_admin(current_user)
    request = await update_exchange_status(
        session,
        exchange_id=exchange_id,
        status="rejected",
        processed_by=current_user.id,
    )
    if request is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Exchange not found")

    await record_audit_log(
        session,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="reject_exchange",
        resource="point_exchange",
        resource_id=exchange_id,
        payload={"status": "rejected"},
    )
    await session.commit()
    return PointExchangeResponse.model_validate(request)
