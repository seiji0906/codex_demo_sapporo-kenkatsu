from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel


class NotificationCreateRequest(BaseModel):
    title: str
    body: str
    segment_tags: list[str] | None = None
    scheduled_at: datetime | None = None


class NotificationRead(BaseModel):
    id: int
    title: str
    body: str
    status: str
    scheduled_at: datetime | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class NotificationReceiptRead(BaseModel):
    notification_id: int
    delivered_at: datetime | None = None
    opened_at: datetime | None = None


class NotificationListResponse(BaseModel):
    items: list[NotificationRead]


class NotificationFeedItem(BaseModel):
    id: int
    title: str
    body: str
    delivered_at: datetime | None = None
    opened_at: datetime | None = None


class NotificationFeedResponse(BaseModel):
    items: list[NotificationFeedItem]
