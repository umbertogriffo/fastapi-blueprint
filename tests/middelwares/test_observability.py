from config import get_settings
from fastapi import FastAPI, status
from middlewares.observability import EXCEPTIONS, PrometheusMiddleware
from starlette.testclient import TestClient


def test_increment_exception_metric(client: TestClient):
    """
    Test that creating a user with a reserved name increments the Prometheus exception metric.
    """
    settings = get_settings()

    metric = EXCEPTIONS.labels(
        method="POST",
        path="/users/check",
        exception_type="InvalidValue",
        app_name=settings.APP_NAME,
    )
    count_before = metric._value.get()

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
    assert metric._value.get() == count_before + 1


def test_dispatch_still_counts_escaping_exceptions():
    """
    Test that the PrometheusMiddleware dispatch method still counts exceptions that escape the middleware.
    """
    test_app = FastAPI()
    test_app.add_middleware(PrometheusMiddleware, app_name="exception-test")

    @test_app.get("/error")
    async def error_route():
        raise ValueError("unhandled")

    metric = EXCEPTIONS.labels(
        method="GET",
        path="/error",
        exception_type="ValueError",
        app_name="exception-test",
    )
    count_before = metric._value.get()
    response = TestClient(test_app, raise_server_exceptions=False).get("/error")

    assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
    assert metric._value.get() == count_before + 1
