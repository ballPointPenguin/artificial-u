import asyncio
import logging
import os
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager

import anyio.to_thread
from fastapi import Depends, FastAPI

from artificial_u.api.cloudwatch_metrics import (
    cloudwatch_metrics_enabled,
    cloudwatch_metrics_interval_sec,
    cloudwatch_metrics_loop,
)
from artificial_u.api.dependencies import get_repository_factory
from artificial_u.api.events import JobEventHub
from artificial_u.api.middlewares.cors_middleware import setup_cors
from artificial_u.api.middlewares.error_handler import add_error_handlers
from artificial_u.api.middlewares.logging_middleware import LoggingMiddleware
from artificial_u.api.routers.admin_elevenlabs import router as admin_elevenlabs_router
from artificial_u.api.routers.courses import router as courses_router
from artificial_u.api.routers.departments import router as departments_router
from artificial_u.api.routers.faculties import router as faculties_router
from artificial_u.api.routers.featured import router as featured_router
from artificial_u.api.routers.health import router as health_router
from artificial_u.api.routers.index import router as index_router
from artificial_u.api.routers.jobs import router as jobs_router
from artificial_u.api.routers.lecture_listen import router as lecture_listen_router
from artificial_u.api.routers.lectures import router as lectures_router
from artificial_u.api.routers.playlists import router as playlists_router
from artificial_u.api.routers.preferences import router as preferences_router
from artificial_u.api.routers.professors import router as professors_router
from artificial_u.api.routers.quickstart import router as quickstart_router
from artificial_u.api.routers.search import router as search_router
from artificial_u.api.routers.share import router as share_router
from artificial_u.api.routers.stats import router as stats_router
from artificial_u.api.routers.students import router as students_router
from artificial_u.api.routers.tags import router as tags_router
from artificial_u.api.routers.topics import course_topics_router
from artificial_u.api.routers.topics import router as topics_router
from artificial_u.api.routers.voices import router as voice_router
from artificial_u.api.telemetry import process_telemetry_loop
from artificial_u.api.tracemalloc_diag import (
    TracemallocDriftTracer,
    install_tracemalloc_sigusr1_handler,
    tracemalloc_enabled,
)
from artificial_u.api.utils.logging import setup_logging
from artificial_u.api.worker import Worker
from artificial_u.config import get_settings
from artificial_u.config.settings import Environment
from artificial_u.services.http_client import close_shared_async_client


def create_application() -> FastAPI:
    """
    Factory function to create and configure the FastAPI application
    """
    settings = get_settings()

    # Setup logging first
    setup_logging(settings)

    # Prepare worker now so it's available in lifespan closure
    repository_factory = get_repository_factory()
    job_events = JobEventHub()
    worker = Worker(repository_factory, event_hub=job_events)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # Store repository factory in app state for cleanup
        app.state.repository_factory = repository_factory
        # attach event hub to app state for routers and worker to use
        app.state.job_events = job_events
        # attach worker for telemetry/introspection
        app.state.worker = worker

        telemetry_task: asyncio.Task | None = None
        cloudwatch_task: asyncio.Task | None = None
        tracer: TracemallocDriftTracer | None = None
        if os.environ.get("DIAG_PROCESS_METRICS", "").strip() == "1":
            try:
                interval = float(os.environ.get("DIAG_PROCESS_METRICS_INTERVAL_SEC", "30"))
            except ValueError:
                interval = 30.0
            telemetry_task = asyncio.create_task(process_telemetry_loop(app, interval_sec=interval))
        if cloudwatch_metrics_enabled():
            cloudwatch_task = asyncio.create_task(
                cloudwatch_metrics_loop(app, interval_sec=cloudwatch_metrics_interval_sec())
            )

        # Dedicated executor for blocking offloads (asyncio.to_thread). It belongs to this
        # event loop, which shuts it down when it closes, so build a new one per startup
        # rather than reusing an executor a previous loop has already shut down.
        asyncio.get_running_loop().set_default_executor(ThreadPoolExecutor(max_workers=8))

        # Cap the threadpool that runs sync route handlers (see API_THREADPOOL_SIZE)
        anyio.to_thread.current_default_thread_limiter().total_tokens = settings.API_THREADPOOL_SIZE
        await worker.start()

        if tracemalloc_enabled():
            tracer = TracemallocDriftTracer(top_n=25, max_frames=25)
            tracer.start()
            # Capture baseline after worker start so imports + pools are stable.
            tracer.set_baseline()
            install_tracemalloc_sigusr1_handler(app, tracer)

        try:
            yield
        finally:
            if cloudwatch_task and not cloudwatch_task.done():
                cloudwatch_task.cancel()
                try:
                    await cloudwatch_task
                except asyncio.CancelledError:
                    pass
            if telemetry_task and not telemetry_task.done():
                telemetry_task.cancel()
                try:
                    await telemetry_task
                except asyncio.CancelledError:
                    pass

            # Stop worker first
            await worker.stop()

            # Close SSE connections by clearing the hub
            try:
                if hasattr(app.state, "job_events") and app.state.job_events:
                    await app.state.job_events.close()
            except Exception as e:
                logger = logging.getLogger(__name__)
                logger.warning(f"Error closing SSE connections: {e}")

            # Close shared outbound HTTP client.
            try:
                await close_shared_async_client()
            except Exception as e:
                logger = logging.getLogger(__name__)
                logger.warning(f"Error closing shared HTTP client: {e}")

            # Dispose of database engines to close connections
            try:
                app.state.repository_factory.dispose_engines()
            except Exception as e:
                logger = logging.getLogger(__name__)
                logger.warning(f"Error disposing repository engines: {e}")

            # Give a moment for connections to close
            await asyncio.sleep(0.1)

    app = FastAPI(
        title="Artificial University API",
        description="""
        API for Artificial University, managing audio generations and model interactions
        """,
        version="0.1.0",
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
        # Add global dependencies that will be applied to all routes
        dependencies=[Depends(get_repository_factory)],
        # Use debug mode only in development environment
        debug=settings.environment == Environment.DEVELOPMENT,
        lifespan=lifespan,
    )

    # Configure CORS
    setup_cors(app)

    # Add custom middlewares
    app.add_middleware(LoggingMiddleware)

    # Add error handlers
    add_error_handlers(app)

    # Include routers with proper prefixes
    app.include_router(index_router, prefix="/api")
    app.include_router(health_router, prefix="/api/v1")
    app.include_router(courses_router, prefix="/api/v1")
    app.include_router(departments_router, prefix="/api/v1")
    app.include_router(faculties_router, prefix="/api/v1")
    app.include_router(featured_router, prefix="/api/v1")
    app.include_router(jobs_router, prefix="/api/v1")
    app.include_router(lectures_router, prefix="/api/v1")
    app.include_router(lecture_listen_router, prefix="/api/v1")
    app.include_router(admin_elevenlabs_router, prefix="/api/v1")
    app.include_router(playlists_router, prefix="/api/v1")
    app.include_router(preferences_router, prefix="/api/v1")
    app.include_router(professors_router, prefix="/api/v1")
    app.include_router(students_router, prefix="/api/v1")
    app.include_router(tags_router, prefix="/api/v1")
    app.include_router(course_topics_router, prefix="/api/v1")
    app.include_router(topics_router, prefix="/api/v1")
    app.include_router(voice_router, prefix="/api/v1")
    app.include_router(quickstart_router, prefix="/api/v1")
    app.include_router(search_router, prefix="/api/v1")
    app.include_router(stats_router, prefix="/api/v1")
    # Share / unfurl endpoints for rich link previews (OG/Twitter tags)
    app.include_router(share_router)

    return app


app = create_application()

# For direct execution with Uvicorn
if __name__ == "__main__":
    import uvicorn

    port_env = os.environ.get("FASTAPI_PORT", "8000")
    try:
        port = int(port_env)
    except ValueError:
        logging.getLogger(__name__).warning(
            "Invalid FASTAPI_PORT '%s'; falling back to 8000", port_env
        )
        port = 8000

    uvicorn.run(
        "artificial_u.api.app:app",
        host="0.0.0.0",
        port=port,
        reload=True,
        # Add timeout options for better shutdown behavior during development
        access_log=False,  # Disable access log during development to reduce noise
    )
