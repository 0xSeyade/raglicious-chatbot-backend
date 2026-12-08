import time
from uuid import uuid4

import structlog
from fastapi import Request, Response
from starlette.middleware.base import RequestResponseEndpoint
from starlette.types import ASGIApp, Message, Receive, Scope, Send

logger = structlog.get_logger()


async def request_context_middleware(
    request: Request,
    call_next: RequestResponseEndpoint,
) -> Response:
    request_id = str(uuid4())
    start_time = time.perf_counter()

    structlog.contextvars.clear_contextvars()
    structlog.contextvars.bind_contextvars(
        request_id=request_id,
    )

    logger.info(
        "http_request_started",
        method=request.method,
        path=request.url.path,
    )

    try:
        response = await call_next(request)
        duration_ms = round(
            (time.perf_counter() - start_time) * 1000,
            2,
        )

        logger.info(
            "http_request_completed",
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            duration_ms=duration_ms,
        )

        response.headers["X-Request-ID"] = request_id

        return response

    except Exception:
        duration_ms = round(
            (time.perf_counter() - start_time) * 1000,
            2,
        )

        logger.exception(
            "http_request_failed",
            method=request.method,
            path=request.url.path,
            request_id=request_id,
            duration_ms=duration_ms,
        )
        raise

    finally:
        structlog.contextvars.clear_contextvars()


async def security_headers_middleware(
    request: Request,
    call_next: RequestResponseEndpoint,
) -> Response:
    response = await call_next(request)

    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"

    return response


class RequestBodyTooLarge(Exception):
    pass


class RequestBodySizeLimitMiddleware:
    def __init__(
        self,
        app: ASGIApp,
        max_request_body_bytes: int,
    ) -> None:
        self.app = app
        self.max_request_body_bytes = max_request_body_bytes

    async def __call__(
        self,
        scope: Scope,
        receive: Receive,
        send: Send,
    ) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        content_length = dict(scope["headers"]).get(b"content-length")

        if content_length is not None:
            try:
                if int(content_length) > self.max_request_body_bytes:
                    await self._send_error_response(send)
                    return
            except ValueError:
                pass

        received_bytes = 0

        async def receive_with_size_limit() -> Message:
            nonlocal received_bytes

            message = await receive()

            if message["type"] == "http.request":
                received_bytes += len(message.get("body", b""))

                if received_bytes > self.max_request_body_bytes:
                    raise RequestBodyTooLarge()

            return message

        try:
            await self.app(scope, receive_with_size_limit, send)

        except RequestBodyTooLarge:
            await self._send_error_response(send)

    async def _send_error_response(self, send: Send) -> None:
        body = b'{"detail": "Request body too large"}'

        await send(
            {
                "type": "http.response.start",
                "status": 413,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"content-length", str(len(body)).encode()),
                ],
            }
        )

        await send(
            {
                "type": "http.response.body",
                "body": body,
            }
        )
