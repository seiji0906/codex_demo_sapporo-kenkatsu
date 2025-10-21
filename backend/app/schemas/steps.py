from __future__ import annotations

from datetime import date

from pydantic import BaseModel


class StepSyncRequest(BaseModel):
    measurement_date: date
    steps: int


class StepSyncResponse(BaseModel):
    measurement_date: date
    steps: int
    points_awarded: int
