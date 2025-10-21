"""Security helpers for password hashing and JWT handling."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Mapping

import jwt
from passlib.context import CryptContext

from backend.app.core import get_settings

pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Return True if the given password matches the stored hash."""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Hash the provided password for storage."""
    return pwd_context.hash(password)


@dataclass(slots=True)
class TokenPayload:
    """Subset of JWT claims used across dependencies."""

    subject: str
    token_id: str
    issued_at: datetime
    expires_at: datetime
    claims: Mapping[str, Any]


def create_access_token(
    *,
    subject: str,
    token_id: str,
    expires_delta: timedelta,
    extra_claims: Mapping[str, Any] | None = None,
) -> str:
    """Create a signed JWT string."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": subject,
        "jti": token_id,
        "iat": int(now.timestamp()),
        "exp": int((now + expires_delta).timestamp()),
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> TokenPayload:
    """Decode and validate a JWT."""
    settings = get_settings()
    try:
        decoded = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
        )
    except jwt.PyJWTError as exc:  # pragma: no cover - exception mapping
        raise AuthenticationFailed("Invalid token") from exc

    subject = decoded.get("sub")
    token_id = decoded.get("jti")
    issued_at = decoded.get("iat")
    expires_at = decoded.get("exp")
    if not subject or not token_id or issued_at is None or expires_at is None:
        raise AuthenticationFailed("Malformed token.")

    return TokenPayload(
        subject=str(subject),
        token_id=str(token_id),
        issued_at=datetime.fromtimestamp(int(issued_at), tz=timezone.utc),
        expires_at=datetime.fromtimestamp(int(expires_at), tz=timezone.utc),
        claims=decoded,
    )


class AuthenticationFailed(Exception):
    """Raised when token decoding fails."""
