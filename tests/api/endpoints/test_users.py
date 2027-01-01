from config import get_settings
from fastapi import status
from starlette.testclient import TestClient


def test_read_users(client: TestClient):
    settings = get_settings()  # Ensure settings are loaded for API_KEY access
    response = client.get(
        url="/users/",
        headers={"Authorization": settings.API_KEY.get_secret_value()},
    )
    assert response.status_code == status.HTTP_200_OK
    users = response.json()
    assert len(users) == 2
    assert users[0]["name"] == "Rick"
    assert users[1]["name"] == "Morty"


def test_read_user_me(client: TestClient):
    settings = get_settings()  # Ensure settings are loaded for API_KEY access

    response = client.get(
        url="/users/me",
        headers={"Authorization": settings.API_KEY.get_secret_value()},
    )
    assert response.status_code == status.HTTP_200_OK
    user = response.json()
    assert user["name"] == "Umberto"


def test_read_user(client: TestClient):
    settings = get_settings()  # Ensure settings are loaded for API_KEY access

    name = "TestUser"
    response = client.get(
        url=f"/users/{name}",
        headers={"Authorization": settings.API_KEY.get_secret_value()},
    )
    assert response.status_code == status.HTTP_200_OK
    user = response.json()
    assert user["name"] == name


def test_create_user(client: TestClient):
    settings = get_settings()  # Ensure settings are loaded for API_KEY access

    user_data = {"name": "NewUser"}
    response = client.post(
        url="/users/",
        headers={"Authorization": settings.API_KEY.get_secret_value()},
        json=user_data,
    )
    assert response.status_code == status.HTTP_201_CREATED
    user = response.json()
    assert user["name"] == user_data["name"]


def test_create_user_invalid_data(client: TestClient):
    settings = get_settings()  # Ensure settings are loaded for API_KEY access

    # Build raw request dict to bypass Pydantic validation
    user_data = {"invalid_field": "NewUser"}

    response = client.post(
        url="/users/",
        headers={"Authorization": settings.API_KEY.get_secret_value()},
        json=user_data,
    )
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    error = response.json()
    assert "name" in error["detail"][0]


def test_create_user_with_check_success(client: TestClient):
    settings = get_settings()  # Ensure settings are loaded for API_KEY access

    user_data = {"name": "ValidUser"}
    response = client.post(
        url="/users/check",
        headers={"Authorization": settings.API_KEY.get_secret_value()},
        json=user_data,
    )
    assert response.status_code == status.HTTP_201_CREATED
    user = response.json()
    assert user["name"] == user_data["name"]


def test_create_user_with_check_reserved_name(client: TestClient):
    settings = get_settings()  # Ensure settings are loaded for API_KEY access

    # Build raw request dict to bypass Pydantic validation
    user_data = {"name": "admin"}

    response = client.post(
        url="/users/check",
        headers={"Authorization": settings.API_KEY.get_secret_value()},
        json=user_data,
    )
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    error = response.json()
    assert "Username 'admin' is reserved" in error["detail"]


def test_create_user_with_check_invalid_data(client: TestClient):
    settings = get_settings()  # Ensure settings are loaded for API_KEY access

    # Build raw request dict to bypass Pydantic validation
    user_data = {"name": ""}

    response = client.post(
        url="/users/check",
        headers={"Authorization": settings.API_KEY.get_secret_value()},
        json=user_data,
    )
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
