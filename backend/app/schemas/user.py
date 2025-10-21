from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, Field


class UserProfileRead(BaseModel):
    phone: str | None = None
    email: str | None = None
    segment_tags: list[str] | None = None

    model_config = {"from_attributes": True}


class UserSummary(BaseModel):
    id: int
    kkp_id: str
    full_name: str | None = None
    name_kana: str | None = None
    status: str
    is_active: bool
    created_at: datetime
    points_balance: int = 0
    recent_steps: int = 0

    model_config = {"from_attributes": True}


class UserRead(BaseModel):
    """Representation of the authenticated user."""

    id: int
    kkp_id: str
    full_name: str | None = None
    name_kana: str | None = None
    birth_date: date | None = None
    gender: str | None = None
    address: str | None = None
    care_level: str | None = None
    role: str
    status: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    profile: UserProfileRead | None = None

    model_config = {"from_attributes": True}


class UserListResponse(BaseModel):
    total: int
    items: list[UserSummary]


class UserUpdateRequest(BaseModel):
    full_name: str | None = None
    name_kana: str | None = None
    birth_date: date | None = None
    gender: str | None = Field(default=None, pattern="^(M|F|-)?$")
    address: str | None = None
    care_level: str | None = None
    phone: str | None = None
    email: str | None = None
    segment_tags: list[str] | None = None
    status: str | None = Field(default=None, pattern="^(ACTIVE|WITHDRAWN|PENDING)$")


class UserWithdrawalRequest(BaseModel):
    reason: str | None = None
