from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class PointGrantRequest(BaseModel):
    points: int
    reason: str
    expires_at: datetime | None = None


class PointGrantResponse(BaseModel):
    user_id: int
    delta: int
    reason: str
    source: str
    created_at: datetime


class PointBalanceResponse(BaseModel):
    balance: int


class PointExchangeRequestPayload(BaseModel):
    points: int
    reward_type: str


class PointExchangeResponse(BaseModel):
    id: int
    user_id: int
    request_points: int
    reward_type: str
    status: str
    requested_at: datetime
    processed_at: datetime | None = None

    model_config = {"from_attributes": True}


class PointHistoryEntry(BaseModel):
    id: int
    occurred_at: datetime
    description: str
    delta: int
    balance_after: int


class PointSummary(BaseModel):
    balance: int
    expiring_soon: int
    exchangeable: int
    history: list[PointHistoryEntry]
