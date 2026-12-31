import uvicorn
from config import get_settings

if __name__ == "__main__":
    settings = get_settings()
    uvicorn.run(
        app="main:fastapi_factory",
        factory=True,
        host=settings.HOST,
        port=settings.PORT,
        log_config=None,
        workers=settings.UVICORN_WORKERS,
    )
