import time

from fastapi.routing import iter_route_contexts
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.logging import LoggingInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.trace import ProxyTracerProvider
from prometheus_client import REGISTRY, Counter, Gauge, Histogram
from prometheus_client.openmetrics.exposition import (
    CONTENT_TYPE_LATEST,
    generate_latest,
)
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response
from starlette.routing import Match
from starlette.status import HTTP_500_INTERNAL_SERVER_ERROR
from starlette.types import ASGIApp
from utils.log import get_logger

logger = get_logger()

INFO = Gauge("fastapi_app_info", "FastAPI application information.", ["app_name"])
REQUESTS = Counter(
    "fastapi_requests_total",
    "Total count of requests by method and path.",
    ["method", "path", "app_name"],
)
RESPONSES = Counter(
    "fastapi_responses_total",
    "Total count of responses by method, path and status codes.",
    ["method", "path", "status_code", "app_name"],
)
REQUESTS_PROCESSING_TIME = Histogram(
    "fastapi_requests_duration_seconds",
    "Histogram of requests processing time by path (in seconds)",
    ["method", "path", "app_name"],
)
EXCEPTIONS = Counter(
    "fastapi_exceptions_total",
    "Total count of exceptions raised by path and exception type",
    ["method", "path", "exception_type", "app_name"],
)
REQUESTS_IN_PROGRESS = Gauge(
    "fastapi_requests_in_progress",
    "Gauge of requests by method and path currently being processed",
    ["method", "path", "app_name"],
)


class PrometheusMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp, app_name: str = "fastapi-app") -> None:
        super().__init__(app)
        self.app_name = app_name
        INFO.labels(app_name=self.app_name).inc()

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        """
        Middleware to track Prometheus metrics for incoming requests and their corresponding responses.
        Args:
            request (Request): The incoming request.
            call_next: The next middleware in the chain.

        Returns:
            Response: The response from the next middleware in the chain.

        """
        method = request.method
        path, is_handled_path = self.get_path(request)

        if not is_handled_path:
            return await call_next(request)

        REQUESTS_IN_PROGRESS.labels(
            method=method, path=path, app_name=self.app_name
        ).inc()
        REQUESTS.labels(method=method, path=path, app_name=self.app_name).inc()
        before_time = time.perf_counter()
        try:
            response = await call_next(request)
        except BaseException as e:
            # Tracks exceptions that escape downstream only to record a metric, then re-raises them.
            # Note that this will not track exceptions that are handled downstream, such as HTTPExceptions.
            # prometheus_http_exception_handler in exception_handlers.py tracks handled HTTPExceptions to increment Prometheus
            # exception metrics, including 4xx responses.
            status_code = HTTP_500_INTERNAL_SERVER_ERROR
            EXCEPTIONS.labels(
                method=method,
                path=path,
                exception_type=type(e).__name__,
                app_name=self.app_name,
            ).inc()
            raise
        else:
            status_code = response.status_code
            after_time = time.perf_counter()
            # retrieve trace id for exemplar
            span = trace.get_current_span()
            trace_id = trace.format_trace_id(span.get_span_context().trace_id)

            REQUESTS_PROCESSING_TIME.labels(
                method=method, path=path, app_name=self.app_name
            ).observe(after_time - before_time, exemplar={"TraceID": trace_id})
        finally:
            RESPONSES.labels(
                method=method,
                path=path,
                status_code=status_code,
                app_name=self.app_name,
            ).inc()
            REQUESTS_IN_PROGRESS.labels(
                method=method, path=path, app_name=self.app_name
            ).dec()

        return response

    @staticmethod
    def get_path(request: Request) -> str | bool:
        for route_context in iter_route_contexts(request.app.routes):
            match, child_scope = route_context.matches(request.scope)
            if match == Match.FULL:
                return route_context.path, True

        return request.url.path, False


def metrics(request: Request) -> Response:
    return Response(
        generate_latest(REGISTRY), headers={"Content-Type": CONTENT_TYPE_LATEST}
    )


def setting_otlp(
    app: ASGIApp,
    app_name: str,
    endpoint: str,
    log_correlation: bool = True,
) -> None:
    """
    Set up OpenTelemetry OTLP exporter for FastAPI application.

    Args:
        app: FastAPI application instance.
        app_name: Name of the application for resource identification.
        endpoint: OTLP gRPC endpoint for exporting traces.
        log_correlation: Whether to enable log correlation with OpenTelemetry traces. When enabled (True, the default),
                         LoggingInstrumentor injects the active trace ID and span ID into application log records.
                         When disabled, logs remain unchanged and trace/span IDs are not automatically added.
                         Tracing and the OTLP exporter still work; only the logs-to-traces correlation is skipped.
    """
    provider = trace.get_tracer_provider()

    if isinstance(provider, ProxyTracerProvider):
        provider = TracerProvider(
            resource=Resource.create(
                {
                    "service.name": app_name,
                }
            )
        )

        exporter = OTLPSpanExporter(
            endpoint=endpoint,
            insecure=True,
        )

        provider.add_span_processor(BatchSpanProcessor(exporter))

        trace.set_tracer_provider(provider)

    else:
        logger.info("Using existing OpenTelemetry TracerProvider")

    if log_correlation:
        instrumentor = LoggingInstrumentor()

        if not instrumentor.is_instrumented_by_opentelemetry:
            instrumentor.instrument(
                inject_trace_context=True,
                set_logging_format=False,
            )

    FastAPIInstrumentor.instrument_app(
        app,
        tracer_provider=provider,
    )

    logger.info(
        "OpenTelemetry configured",
        extra={
            "service_name": app_name,
        },
    )
