from __future__ import annotations

from fastapi.testclient import TestClient
from starlette.middleware.cors import CORSMiddleware

from backend.app.core import get_settings
from backend.app.main import create_app


def test_app_health_endpoint_available() -> None:
    app = create_app()
    client = TestClient(app)

    response = client.get("/healthz")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_app_uses_settings_metadata() -> None:
    settings = get_settings()
    app = create_app()

    assert app.title == settings.project_name
    assert app.version == settings.api_version


def test_cors_configuration_applies_settings() -> None:
    settings = get_settings()
    app = create_app()

    cors_middleware = next(
        (middleware for middleware in app.user_middleware if middleware.cls is CORSMiddleware),
        None,
    )
    assert cors_middleware is not None

    expected_credentials = settings.cors_allow_credentials
    if "*" in settings.cors_allow_origins:
        expected_credentials = False

    config = cors_middleware.kwargs

    assert config["allow_origins"] == settings.cors_allow_origins
    assert config["allow_credentials"] is expected_credentials
    assert config["allow_methods"] == settings.cors_allow_methods
    assert config["allow_headers"] == settings.cors_allow_headers
