import os
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_PATH = Path(__file__).parent.parent

"""
The class Settings will attempt to determine the values of any fields not passed as keyword arguments by reading either
from the environment or a .env file in the service_guide_design folder.
(Default values will still be used if the matching environment variable is not set.)
(Environment variables will always take priority over values loaded from a dotenv file.)
"""


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT_PATH / ".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
    )
    # Application Configuration
    SERVICE_NAME: str = "service-api"
    HOST: str = "0.0.0.0"
    PORT: int = 8080
    ORIGINS: list = [
        "http://localhost",
        f"http://localhost:{PORT}",
    ]
    # Note: A single Uvicorn worker is probably what you would want to use when using a distributed container management
    # system like Kubernetes.
    UVICORN_WORKERS: int = max(
        1, os.cpu_count() - 1
    )  # Use all available CPU cores minus one for the main process

    # Database Configuration
    DATABASE_URL: str = "sqlite:///database.db"

    # Logging Configuration
    LOG_LEVEL: str = "INFO"
    LOG_DATABASE_QUERIES: bool = False
    # Note: in Kubernetes or Docker, disable LOG_SAVE_ON_FILE.
    # Container logs should go to stdout/stderr, with retention and persistence managed by your logging infrastructure.
    LOG_SAVE_ON_FILE: bool = False

    # Observability
    PROMETHEUS_ENABLED: bool = True
    OTLP_ENABLED: bool = True
    OTLP_GRPC_ENDPOINT: str = "tempo:4317"

    # Authentication and Authorization
    API_KEY: SecretStr


settings = Settings()  # type: ignore


def init_whatever():
    # Initialise whatever
    ...
