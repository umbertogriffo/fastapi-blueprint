import json

from config import get_settings
from fastapi import Request, Response
from fastapi.encoders import jsonable_encoder
from fastapi.exception_handlers import (
    http_exception_handler as default_http_exception_handler,
)
from fastapi.exceptions import HTTPException
from fastapi.responses import JSONResponse
from middlewares.observability import EXCEPTIONS, PrometheusMiddleware
from starlette import status
from utils.log import get_logger

logger = get_logger()


async def validation_exception_handler(request: Request, exc):
    """
    The exception handler to intercept RequestValidationError and ValidationError making sure we’ll have a consistent
    error response format.
    The first argument is the request object, and the second argument is the exception object.

    Args:
        request: The request that caused the exception.
        exc: The exception object that was raised.
    Returns:
        A JSON response with the error code and message.
    """
    exc_json = jsonable_encoder({"detail": exc.errors()})

    response = {"detail": []}
    for error in exc_json["detail"]:
        response["detail"].append(f"{error['loc'][-1]}: {error['msg']}")

    logger.error(
        f"The client sent invalid data!: {json.dumps(response)}",
        exc_info=True,
        stack_info=True,
    )

    return JSONResponse(response, status_code=status.HTTP_422_UNPROCESSABLE_CONTENT)


async def prometheus_http_exception_handler(
    request: Request, exc: HTTPException
) -> Response:
    """
    Handled HTTPExceptions to increment Prometheus exception metrics, including 4xx responses,
    while FastAPI’s built-in handler preserves the response behavior.
    """

    settings = get_settings()

    path, _ = PrometheusMiddleware.get_path(request)
    cause = exc.__cause__
    exception_type = type(cause if cause is not None else exc).__name__
    EXCEPTIONS.labels(
        method=request.method,
        path=path,
        exception_type=exception_type,
        app_name=settings.APP_NAME,
    ).inc()
    return await default_http_exception_handler(request, exc)
