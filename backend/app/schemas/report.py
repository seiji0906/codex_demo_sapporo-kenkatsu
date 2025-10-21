from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class ReportRequest(BaseModel):
    name: str
    description: str | None = None


class ReportRead(BaseModel):
    id: int
    name: str
    description: str | None = None
    file_path: str | None = None
    generated_at: datetime

    model_config = {"from_attributes": True}
