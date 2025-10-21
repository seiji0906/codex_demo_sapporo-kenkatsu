"""Application API router registry."""

from fastapi import APIRouter

from backend.app.api.routes.admin_events import router as admin_events_router
from backend.app.api.routes.admin_inquiries import router as admin_inquiries_router
from backend.app.api.routes.admin_notifications import router as admin_notifications_router
from backend.app.api.routes.admin_organizers import router as admin_organizers_router
from backend.app.api.routes.admin_surveys import router as admin_surveys_router
from backend.app.api.routes.admin_users import router as admin_users_router
from backend.app.api.routes.auth import router as auth_router
from backend.app.api.routes.dashboard import router as dashboard_router
from backend.app.api.routes.events import router as events_router
from backend.app.api.routes.inquiries import router as inquiries_router
from backend.app.api.routes.notifications import router as notifications_router
from backend.app.api.routes.points import router as points_router
from backend.app.api.routes.reports import router as reports_router
from backend.app.api.routes.steps import router as steps_router
from backend.app.api.routes.surveys import router as surveys_router

api_router = APIRouter()
api_router.include_router(auth_router, prefix="/auth", tags=["auth"])
api_router.include_router(admin_users_router, prefix="/admin", tags=["admin"])
api_router.include_router(admin_organizers_router, prefix="/admin", tags=["admin"])
api_router.include_router(admin_events_router, prefix="/admin", tags=["admin"])
api_router.include_router(admin_notifications_router, prefix="/admin", tags=["admin"])
api_router.include_router(admin_surveys_router, prefix="/admin", tags=["admin"])
api_router.include_router(admin_inquiries_router, prefix="/admin", tags=["admin"])
api_router.include_router(reports_router, prefix="/admin", tags=["admin"])
api_router.include_router(dashboard_router, prefix="/dashboard", tags=["dashboard"])
api_router.include_router(events_router, tags=["events"])
api_router.include_router(points_router, tags=["points"])
api_router.include_router(steps_router, tags=["steps"])
api_router.include_router(notifications_router, tags=["notifications"])
api_router.include_router(surveys_router, tags=["surveys"])
api_router.include_router(inquiries_router, tags=["inquiries"])

__all__ = ["api_router"]
