from __future__ import annotations

from pydantic import BaseModel


class UserImportResponse(BaseModel):
    total: int
    created: int
    updated: int
    failed: int
    results_csv: str
