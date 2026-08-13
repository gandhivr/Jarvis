"""JARVIS Core API entry point."""

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from jarvis import __version__
from jarvis.api.deps import verify_api_key
from jarvis.api.routes import api_router
from jarvis.api.routes.websocket import metrics_broadcaster
from jarvis.core.config import get_settings
from jarvis.core.exceptions import JarvisError
from jarvis.core.logging import setup_logging
from jarvis.core.security import ensure_api_key
from jarvis.db.session import init_db
from jarvis.plugins.base import PluginManager

logger = logging.getLogger("jarvis.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    settings = get_settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    key = ensure_api_key()
    logger.info("Local API key file: %s", settings.data_dir / ".api_key")

    await init_db()
    plugin_manager = PluginManager()
    await plugin_manager.load_all()
    app.state.plugin_manager = plugin_manager

    # Start workspace background watcher
    from jarvis.services.watcher import WorkspaceWatcherService
    watcher_service = WorkspaceWatcherService()
    watcher_service.start()
    app.state.watcher = watcher_service

    # Trigger baseline codebase indexing in the background
    from jarvis.services.indexer import CodebaseIndexerService
    from jarvis.db.session import get_session_factory
    async def _run_initial_indexing():
        logger.info("Codebase RAG: Starting baseline indexing...")
        session_factory = get_session_factory()
        async with session_factory() as session:
            try:
                indexer = CodebaseIndexerService()
                await indexer.index_workspace(session)
                await session.commit()
                logger.info("Codebase RAG: Baseline indexing completed successfully.")
            except Exception as e:
                logger.exception("Codebase RAG: Failed to perform initial indexing: %s", e)
    asyncio.create_task(_run_initial_indexing())

    metrics_task = asyncio.create_task(metrics_broadcaster())
    logger.info("JARVIS API v%s listening on %s:%s", __version__, settings.host, settings.port)
    yield

    metrics_task.cancel()
    # Stop workspace background watcher
    await watcher_service.stop()
    try:
        await metrics_task
    except asyncio.CancelledError:
        pass


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:1420",
            "http://127.0.0.1:1420",
            "tauri://localhost",
            "https://tauri.localhost",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(JarvisError)
    async def jarvis_error_handler(_: Request, exc: JarvisError):
        return JSONResponse(
            status_code=400,
            content={"error": {"code": exc.code, "message": exc.message, "details": exc.details}},
        )

    app.include_router(api_router, dependencies=[Depends(verify_api_key)])
    return app


app = create_app()


def run() -> None:
    import uvicorn

    settings = get_settings()
    uvicorn.run(
        "jarvis.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )


if __name__ == "__main__":
    run()
