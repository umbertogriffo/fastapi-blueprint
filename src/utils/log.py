import datetime
import json
import logging
import sys
from logging import Formatter
from logging.handlers import RotatingFileHandler

from config import get_settings


def convert_timestamp_to_date(timestamp: float) -> str:
    """
    Converts a Unix timestamp to a formatted date-time string.

    Args:
        timestamp (float): The Unix timestamp to be converted.

    Returns:
        str: The formatted date-time string in the format 'YYYY-MM-DD HH:MM:SS,mmm'.
    """
    # Convert the timestamp to a datetime object
    dt_object = datetime.datetime.fromtimestamp(timestamp, tz=datetime.timezone.utc)

    # Format the datetime object to the desired string format
    formatted_time = dt_object.strftime("%Y-%m-%d %H:%M:%S,%f")[:-3]

    return formatted_time


class JsonFormatter(Formatter):
    """
    Subclassing `logging.Formatter` and overriding the format method.
    This method takes in the log record, using which we can construct our JSON log record.
    We then add our formatter to the Root logger, remove other handlers and import this new logger module into our
    main application.
    """

    def __init__(self):
        super(JsonFormatter, self).__init__()

    def format(self, record: logging.LogRecord) -> str:
        timestamp = convert_timestamp_to_date(record.created)

        log_record = {
            "timestamp": timestamp,
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        # Application context
        for field in (
            "request",
            "response",
            "service_name",
            "process_time_ms",
        ):
            value = getattr(record, field, None)
            if value is not None:
                log_record[field] = value

        # OpenTelemetry correlation
        trace_id: str | None = getattr(record, "otelTraceID", None)
        span_id: str | None = getattr(record, "otelSpanID", None)
        service_name: str | None = getattr(record, "otelServiceName", None)

        if trace_id and trace_id != "0":
            log_record["trace_id"] = trace_id

        if span_id and span_id != "0":
            log_record["span_id"] = span_id

        if service_name:
            log_record["service_name"] = service_name

        # Exception information
        if record.exc_info:
            log_record["exception"] = self.formatException(record.exc_info)

        if record.stack_info:
            log_record["stack_trace"] = self.formatStack(record.stack_info)

        return json.dumps(log_record, default=str, ensure_ascii=False)


def get_logger():
    settings = get_settings()

    logger = logging.root
    logger.setLevel(settings.LOG_LEVEL)

    # Prevent double configuration by checking handlers
    if not logger.hasHandlers():
        # Disable the uvicorn.access logger since we are logging using the `LogMiddleware` middleware
        logging.getLogger("uvicorn.access").disabled = True
        logging.getLogger("uvicorn.access").propagate = False
        # Uvicorn uses the logger named uvicorn.error for server lifecycle messages—including normal startup messages,
        # so they appear with "level": "INFO" and "logger": "uvicorn.error".
        # The name is historical/conventional; the INFO level shows these messages are informational, not errors.
        # https://github.com/Kludex/uvicorn/issues/562
        logging.getLogger("uvicorn.error").name = "uvicorn"

        # Set SQLAlchemy engine logger level
        # https://docs.sqlalchemy.org/en/20/core/engines.html#configuring-logging
        logging.getLogger("sqlalchemy.engine").setLevel(settings.LOG_LEVEL)
        logging.getLogger("sqlalchemy.engine").propagate = settings.LOG_DATABASE_QUERIES
        logging.getLogger("sqlalchemy.pool").setLevel(settings.LOG_LEVEL)

        # Stream handler to stdout
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(settings.LOG_LEVEL)
        handler.setFormatter(
            JsonFormatter()
        )  # Set a JSON formatter for structured logging
        logger.addHandler(handler)

        # File handler (if needed)
        if settings.LOG_SAVE_ON_FILE:
            # Define a handler that writes log messages to a file with rotation
            file_handler = RotatingFileHandler(
                filename="app.log",
                maxBytes=10 * 1024 * 1024,
                backupCount=5,  # 10 MB per file, keep 5 files
            )
            file_handler.setFormatter(JsonFormatter())
            logger.addHandler(file_handler)

    return logger
