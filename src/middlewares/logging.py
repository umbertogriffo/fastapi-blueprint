import time

from fastapi import Request, Response, status
from starlette.middleware.base import BaseHTTPMiddleware
from utils.log import get_logger

logger = get_logger()


class LogMiddleware(BaseHTTPMiddleware):
    """
    FastAPI middleware to log the incoming requests and their corresponding responses.
    """

    async def dispatch(self, request: Request, call_next):
        """
        Logs the incoming request and its response.

        Args:
            request (Request): The incoming request.
            call_next: The next middleware in the chain.

        Returns:
            Response: The response from the next middleware in the chain.
        """

        # Skip logging for the /metrics endpoint to avoid polluting the logs with Prometheus metrics requests
        if request.method == "GET" and request.url.path == "/metrics":
            return await call_next(request)

        logger.info(
            "Request",
            extra={
                "request": {
                    "method": request.method,
                    "url": str(request.url),
                },
            },
        )

        start_time = time.perf_counter()
        response: Response = await call_next(request)

        response_status_code = response.status_code
        process_time_ms = (time.perf_counter() - start_time) * 1000

        if response_status_code == status.HTTP_401_UNAUTHORIZED:
            logger.warning(
                "Unauthorized request",
                extra={
                    "request": {
                        "method": request.method,
                        "url": str(request.url),
                    },
                    "response": {"status_code": response_status_code},
                    "process_time_ms": round(process_time_ms, 2),
                },
            )
        else:
            logger.info(
                "Response",
                extra={
                    "request": {
                        "method": request.method,
                        "url": str(request.url),
                    },
                    "response": {"status_code": response_status_code},
                    "process_time_ms": round(process_time_ms, 2),
                },
            )

        return response
