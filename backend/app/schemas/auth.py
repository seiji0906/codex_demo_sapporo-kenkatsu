from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class TokenRequest(BaseModel):
    """Login payload for token issuance."""

    kkp_id: str = Field(..., examples=["KKP-0001"])
    password: str = Field(..., min_length=1)


class TokenResponse(BaseModel):
    """Response returned after successful authentication."""

    access_token: str
    token_type: str = "bearer"
    expires_at: datetime
