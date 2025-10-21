from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class InquiryCreateRequest(BaseModel):
    channel: str
    subject: str
    message: str


class InquiryUpdateRequest(BaseModel):
    status: str | None = None
    handled_by: int | None = None
    handled_at: datetime | None = None
    remark: str | None = None


class InquiryRead(BaseModel):
    id: int
    user_id: int | None = None
    channel: str
    subject: str
    message: str
    status: str
    handled_by: int | None = None
    handled_at: datetime | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class InquiryListResponse(BaseModel):
    items: list[InquiryRead]
