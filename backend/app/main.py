"""Application entrypoint for FastAPI."""

from __future__ import annotations

import logging
import time

import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.app.api import api_router
from backend.app.api.routes.health import router as health_router
from backend.app.core import get_settings
from backend.app.jobs import shutdown_scheduler, start_scheduler

settings = get_settings()


def configure_logging() -> None:
    logging.basicConfig(level=logging.INFO)
    structlog.configure(
        processors=[
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.add_log_level,
            structlog.processors.JSONRenderer(),
        ]
    )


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

    configure_logging()
    configure_cors(app)
    app.include_router(health_router)
    app.include_router(api_router, prefix=settings.api_prefix)

    @app.middleware("http")
    async def log_requests(request, call_next):
        logger = structlog.get_logger("request")
        start = time.perf_counter()
        response = await call_next(request)
        duration = (time.perf_counter() - start) * 1000
        logger.info(
            "http_request",
            method=request.method,
            path=request.url.path,
            status=response.status_code,
            duration_ms=round(duration, 2),
        )
        return response

    @app.middleware("http")
    async def log_requests(request, call_next):
        logger = structlog.get_logger("request")
        start = time.perf_counter()
        response = await call_next(request)
        duration = (time.perf_counter() - start) * 1000
        logger.info(
            "http_request",
            method=request.method,
            path=request.url.path,
            status=response.status_code,
            duration_ms=round(duration, 2),
        )
        return response

    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        structlog.get_logger("error").exception(
            "unhandled_exception",
            path=request.url.path,
        )
        return JSONResponse(status_code=500, content={"detail": "Internal Server Error"})

    @app.on_event("startup")
    async def _startup() -> None:
        start_scheduler()

    @app.on_event("shutdown")
    async def _shutdown() -> None:
        shutdown_scheduler()

    return app


app = create_app()
