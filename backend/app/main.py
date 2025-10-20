from fastapi import FastAPI


def create_app() -> FastAPI:
    """
    Instantiate the FastAPI application.
    The full configuration (middleware, routers, etc.) will be wired later.
    """
    app = FastAPI(title="Kintai Health Point API", version="0.1.0")

    @app.get("/healthz", tags=["health"])
    async def healthcheck() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
