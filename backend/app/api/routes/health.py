"""Health check endpoints."""

from fastapi import APIRouter


router = APIRouter(tags=["health"])


@router.get("/healthz", summary="Health check")
async def healthcheck() -> dict[str, str]:
    """Return simple heartbeat information."""
    return {"status": "ok"}
