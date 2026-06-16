import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

logger = structlog.get_logger(__name__)


def create_app() -> FastAPI:
    app = FastAPI(
        title="Cloud Agent Platform",
        description="自主 AI Agent 云端运行平台",
        version="0.1.0",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Import routes lazily to avoid circular imports
    from .routes import tasks_router, ws_router

    app.include_router(tasks_router, prefix="/api/v1")
    if ws_router is not None:
        app.include_router(ws_router, prefix="/api/v1")

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    return app


app = create_app()
