from uuid import UUID
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from app.main import app
from app.api.middleware import (
    RequestBodySizeLimitMiddleware,
    request_context_middleware,
    security_headers_middleware,
)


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


def test_api_returns_correct_security_headers() -> None:
    test_app = FastAPI()

    test_app.middleware("http")(security_headers_middleware)

    @test_app.get("/test")
    async def test_endpoint():
        return {"status": "ok"}

    with TestClient(test_app) as client:
        response = client.get("/test")

    assert response.status_code == 200
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert (
        response.headers["Permissions-Policy"]
        == "camera=(), microphone=(), geolocation=()"
    )


def create_limited_test_app() -> FastAPI:
    test_app = FastAPI()

    test_app.add_middleware(
        RequestBodySizeLimitMiddleware,
        max_request_body_bytes=10,
    )

    @test_app.post("/test")
    async def test_endpoint(request: Request):
        body = await request.body()
        return {"size": len(body)}

    return test_app


def test_request_body_exceeding_limit_returns_413() -> None:
    test_app = create_limited_test_app()

    with TestClient(test_app) as client:
        response = client.post(
            "/test",
            content=b"12345678901",
        )

    assert response.status_code == 413
    assert response.json() == {
        "detail": "Request body too large",
    }


def test_request_body_within_limit_is_processed() -> None:
    test_app = create_limited_test_app()

    with TestClient(test_app) as client:
        response = client.post(
            "/test",
            content=b"1234567890",
        )

    assert response.status_code == 200
    assert response.json() == {"size": 10}


def test_request_body_without_content_length_is_limited() -> None:
    test_app = create_limited_test_app()

    with TestClient(test_app) as client:
        response = client.post(
            "/test",
            content=iter([b"12345", b"678901"]),
        )

    assert "content-length" not in response.request.headers
    assert response.status_code == 413
    assert response.json() == {
        "detail": "Request body too large",
    }
