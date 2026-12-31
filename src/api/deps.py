from typing import Annotated, Generator

import state
from config import get_settings
from fastapi import Depends, HTTPException
from fastapi.security import APIKeyHeader
from sqlmodel import Session
from starlette import status
from utils.log import get_logger

logger = get_logger()
"""
Defines dependencies used by the endpoints.
"""


def get_db_session() -> Generator[Session, None, None]:
    """
    Dependency function to get a database session.
    It creates a new database session and close the session after the operation has ended.
    """
    with Session(state.engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_db_session)]


def api_key_auth(api_key: str = Depends(APIKeyHeader(name="Authorization"))) -> None:
    """
    Dependency function to validate the API key provided in the request headers.
    """
    settings = get_settings()
    if api_key != settings.API_KEY.get_secret_value():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key"
        )
