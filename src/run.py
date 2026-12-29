import uvicorn
from config import settings

if __name__ == "__main__":
    uvicorn.run(
        app="main:app",
        host=settings.HOST,
        port=settings.PORT,
        log_config=None,
        workers=settings.UVICORN_WORKERS,
    )
