from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class EventCreateRequest(BaseModel):
    organizer_id: int
    title: str
    description: str | None = None
    category: str | None = None
    location: str | None = None
    start_at: datetime
    end_at: datetime | None = None
    capacity: int | None = None


class EventUpdateRequest(BaseModel):
    title: str | None = None
    description: str | None = None
    category: str | None = None
    location: str | None = None
    start_at: datetime | None = None
    end_at: datetime | None = None
    capacity: int | None = None
    status: str | None = None


class EventPublishRequest(BaseModel):
    publish: bool = True


class EventRead(BaseModel):
    id: int
    organizer_id: int
    title: str
    description: str | None = None
    category: str | None = None
    location: str | None = None
    start_at: datetime
    end_at: datetime | None = None
    capacity: int | None = None
    status: str
    is_published: bool
    qr_code: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class EventListResponse(BaseModel):
    items: list[EventRead]


class EventAttendanceResponse(BaseModel):
    event_id: int
    user_id: int
    points_granted: int
    attended_at: datetime
