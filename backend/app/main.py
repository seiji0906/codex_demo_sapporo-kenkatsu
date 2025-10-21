"""Application entrypoint for FastAPI."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api import api_router
from backend.app.api.routes.health import router as health_router
from backend.app.core import get_settings

settings = get_settings()


def configure_cors(app: FastAPI) -> None:
    """Register CORS middleware based on settings."""
    allow_origins = settings.cors_allow_origins
    allow_credentials = settings.cors_allow_credentials
    if "*" in allow_origins:
        # Browsers forbid wildcard origins when credentials are allowed.
        allow_credentials = False

    app.add_middleware(
        CORSMiddleware,
        allow_origins=allow_origins,
        allow_credentials=allow_credentials,
        allow_methods=settings.cors_allow_methods,
        allow_headers=settings.cors_allow_headers,
    )


def create_app() -> FastAPI:
    """Instantiate and configure the FastAPI application."""
    app = FastAPI(
        title=settings.project_name,
        version=settings.api_version,
    )

    configure_cors(app)
    app.include_router(health_router)
    app.include_router(api_router, prefix=settings.api_prefix)

    return app


app = create_app()
