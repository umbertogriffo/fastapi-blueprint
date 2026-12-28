from contextlib import asynccontextmanager

import state
import uvicorn
from api.exception_handlers import validation_exception_handler
from api.router import router
from config import init_whatever, settings
from database import create_db_engine
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from middlewares.logging import LogMiddleware
from middlewares.observability import PrometheusMiddleware, metrics, setting_otlp
from pydantic import ValidationError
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


app = FastAPI(title=settings.SERVICE_NAME, version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(LogMiddleware)
# Setting metrics middleware
app.add_middleware(PrometheusMiddleware, app_name=settings.SERVICE_NAME)
app.add_route("/metrics", metrics)

# Setting OpenTelemetry exporter
setting_otlp(app, settings.SERVICE_NAME, settings.OTLP_GRPC_ENDPOINT)

app.include_router(router)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(ValidationError, validation_exception_handler)


@app.get("/")
async def read_root():
    return {"message": f"{settings.SERVICE_NAME} service"}


# Note: A single Uvicorn worker is probably what you would want to use when using a distributed container management system like Kubernetes.

if __name__ == "__main__":
    uvicorn.run(
        app="main:app",
        host=settings.HOST,
        port=settings.PORT,
        log_config=None,
        workers=1,  # max(1, os.cpu_count() - 1),
    )
