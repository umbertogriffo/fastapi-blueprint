from contextlib import asynccontextmanager

import state
from api.exception_handlers import (
    prometheus_http_exception_handler,
    validation_exception_handler,
)
from api.router import router
from config import get_settings, init_whatever
from database import create_db_engine
from fastapi import FastAPI, HTTPException, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from middlewares.logging import LogMiddleware
from middlewares.observability import (
    PrometheusMiddleware,
    metrics,
    setting_otlp,
)
from pydantic import ValidationError
from starlette.responses import RedirectResponse
from utils.log import get_logger

logger = get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_whatever()
    # If you need to initialize resources on startup, do it here.
    # It may be stored in app state object:
    # app.state.some_resource = SomeResource()
    # https://github.com/fastapi/fastapi/discussions/13029

    state.engine = create_db_engine()
    yield

    # Clean up
    if state.engine:
        state.engine.dispose()
        logger.info("Database engine disposed")


def fastapi_factory() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=f"{settings.APP_NAME.upper()} API",
        version=settings.APP_VERSION,
        docs_url="/docs",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.add_middleware(LogMiddleware)

    # Setting Prometheus Metrics Middleware
    if settings.PROMETHEUS_ENABLED:
        app.add_middleware(PrometheusMiddleware, app_name=settings.APP_NAME)
        app.add_route("/metrics", metrics)
        app.add_exception_handler(HTTPException, prometheus_http_exception_handler)
    else:
        logger.warning("Prometheus metrics disabled")

    # Setting OpenTelemetry Exporter
    if settings.OTLP_ENABLED:
        setting_otlp(app, settings.APP_NAME, settings.OTLP_GRPC_ENDPOINT)
    else:
        logger.warning("OpenTelemetry disabled")

    app.include_router(router)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(ValidationError, validation_exception_handler)

    @app.get("/", include_in_schema=False)
    async def read_root():
        return RedirectResponse(
            url="/docs", status_code=status.HTTP_301_MOVED_PERMANENTLY
        )

    return app
