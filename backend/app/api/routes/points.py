"""Point management endpoints."""

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api import get_current_user, get_db_session
from backend.app.models import PointExchangeRequest, PointLedger, User
from backend.app.schemas import (
    PointBalanceResponse,
    PointExchangeRequestPayload,
    PointExchangeResponse,
    PointGrantRequest,
    PointGrantResponse,
    PointHistoryEntry,
    PointSummary,
)
from backend.app.services import (
    get_balance,
    grant_points,
    record_audit_log,
    request_exchange,
    update_exchange_status,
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


@router.get("/points/summary", response_model=PointSummary, summary="ポイントサマリ")
async def get_point_summary(
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> PointSummary:
    balance = await get_balance(session, current_user.id)
    now = datetime.now(timezone.utc)
    soon = now + timedelta(days=30)

    expiring_result = await session.execute(
        select(func.coalesce(func.sum(PointLedger.delta), 0)).where(
            PointLedger.user_id == current_user.id,
            PointLedger.delta > 0,
            PointLedger.expires_at.is_not(None),
            PointLedger.expires_at >= now,
            PointLedger.expires_at <= soon,
        )
    )
    expiring_soon = int(expiring_result.scalar() or 0)

    pending_points_result = await session.execute(
        select(func.coalesce(func.sum(PointExchangeRequest.request_points), 0)).where(
            PointExchangeRequest.user_id == current_user.id,
            PointExchangeRequest.status == "pending",
        )
    )
    pending_points = int(pending_points_result.scalar() or 0)
    exchangeable = max(balance - pending_points, 0)

    ledger_result = await session.execute(
        select(PointLedger).where(PointLedger.user_id == current_user.id).order_by(PointLedger.created_at.asc())
    )
    entries = ledger_result.scalars().all()
    running_balance = 0
    history: list[PointHistoryEntry] = []
    for entry in entries:
        running_balance += entry.delta
        history.append(
            PointHistoryEntry(
                id=entry.id,
                occurred_at=entry.created_at,
                description=entry.reason or "",
                delta=entry.delta,
                balance_after=running_balance,
            )
        )
    history = list(reversed(history[-20:]))

    return PointSummary(
        balance=balance,
        expiring_soon=expiring_soon,
        exchangeable=exchangeable,
        history=history,
    )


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
