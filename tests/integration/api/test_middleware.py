from uuid import UUID
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import app
from app.api.middleware import request_context_middleware


def test_request_has_request_id_header() -> None:
    with TestClient(app) as client:
        response = client.get("api/v1/health")

        assert response.status_code == 200
        assert "X-Request-ID" in response.headers

        # check that request id is a valid UUID
        UUID(response.headers["X-Request-ID"])


def test_each_request_has_unique_request_id() -> None:
    with TestClient(app) as client:
        response_one = client.get("api/v1/health")
        response_two = client.get("api/v1/health")

        assert (
            response_one.headers["X-Request-ID"] != response_two.headers["X-Request-ID"]
        )


def test_failed_request_is_logged_with_request_info(caplog) -> None:
    test_app = FastAPI()

    test_app.middleware("http")(request_context_middleware)

    @test_app.get("/test-error")
    async def trigger_error():
        raise RuntimeError("Something went wrong")

    with TestClient(
        test_app,
        raise_server_exceptions=False,
    ) as client:
        response = client.get("/test-error")

    assert response.status_code == 500

    assert "http_request_failed" in caplog.text
    assert "request_id" in caplog.text
    assert "duration_ms" in caplog.text
    assert "Something went wrong" in caplog.text
