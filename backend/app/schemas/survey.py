from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel


class SurveyCreateRequest(BaseModel):
    title: str
    description: str | None = None
    questions: dict[str, Any]
    reward_points: int = 0
    status: str = "draft"


class SurveyUpdateRequest(BaseModel):
    title: str | None = None
    description: str | None = None
    questions: dict[str, Any] | None = None
    reward_points: int | None = None
    status: str | None = None


class SurveyRead(BaseModel):
    id: int
    title: str
    description: str | None = None
    questions: dict[str, Any]
    reward_points: int
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class SurveyListResponse(BaseModel):
    items: list[SurveyRead]


class SurveyResponsePayload(BaseModel):
    answers: dict[str, Any]
