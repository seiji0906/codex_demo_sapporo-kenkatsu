"""Application API router registry."""

from fastapi import APIRouter

from backend.app.api.routes.admin_users import router as admin_users_router
from backend.app.api.routes.auth import router as auth_router

api_router = APIRouter()
api_router.include_router(auth_router, prefix="/auth", tags=["auth"])
api_router.include_router(admin_users_router, prefix="/admin", tags=["admin"])

__all__ = ["api_router"]
