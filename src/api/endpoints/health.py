import state
from database import check_health_safe
from fastapi import APIRouter
from starlette import status
from utils.log import get_logger

logger = get_logger()

router = APIRouter()


@router.get(
    "/health/liveness",  # Explicit requirement
    operation_id="isAlive",
    summary="Check if the service is healthy.",
    status_code=status.HTTP_200_OK,
    response_description="Return HTTP 200",
)
async def liveness_check():
    return health_check()


@router.get(
    "/health/readiness",
    operation_id="isReady",
    summary="Check if the service and dependencies are healthy; i.e. capable of processing requests.",
    status_code=status.HTTP_200_OK,
    response_description="Return HTTP 200",
)
async def readiness_check():
    return health_check() | dependencies_health_check()


def health_check():
    """
    Health check endpoint.

    Returns:
        dict: Health status.
    """

    status_response = {"status": "OK"}

    return status_response


def dependencies_health_check():
    """
    Check the health of dependencies.

    Returns:
        dict: Health status of dependencies.
    """
    # Here you would typically check the health of your dependencies
    # e.g., database connection, external services, etc.
    # For simplicity, we return a static response.

    if not state.engine:
        logger.error("Database engine is not initialized.")
        return {"database": "FAIL"}

    db_status = check_health_safe(state.engine)
    return {"database": "OK" if db_status else "FAIL"}
