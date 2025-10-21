from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class OrganizerBase(BaseModel):
    name: str
    contact_name: str | None = None
    contact_email: str | None = None
    status: str | None = None


class OrganizerCreateRequest(OrganizerBase):
    name: str


class OrganizerUpdateRequest(BaseModel):
    name: str | None = None
    contact_name: str | None = None
    contact_email: str | None = None
    status: str | None = None


class OrganizerRead(BaseModel):
    id: int
    name: str
    contact_name: str | None = None
    contact_email: str | None = None
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class OrganizerListResponse(BaseModel):
    items: list[OrganizerRead]
