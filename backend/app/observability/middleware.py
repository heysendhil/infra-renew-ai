"""Request-level observability middleware (Tasks 21.1/21.2).

Generates or propagates a `request_id` per HTTP request (from the
`X-Request-ID` header if the caller supplied one - useful for a
frontend/proxy to correlate its own logs - otherwise a new UUID),
emits one structured log line (Task 21.1: request_id, duration,
status; agent/task/investigation_id are null - a request is not tied
to one investigation) and wraps the request in one OTel span
(Task 21.2: "Track API latency"), then echoes the request_id back in
the response header so a caller can correlate.
"""

import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.observability.logging_config import log_event
from app.observability.tracing import traced_span

REQUEST_ID_HEADER = "X-Request-ID"


class ObservabilityMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        request_id = request.headers.get(REQUEST_ID_HEADER) or str(uuid.uuid4())
        start = time.monotonic()

        with traced_span(
            f"{request.method} {request.url.path}",
            attributes={"http.method": request.method, "http.path": request.url.path, "request_id": request_id},
        ) as span:
            try:
                response = await call_next(request)
            except Exception as exc:
                duration_ms = (time.monotonic() - start) * 1000
                log_event(
                    message=f"{request.method} {request.url.path}",
                    request_id=request_id,
                    duration_ms=duration_ms,
                    status="error",
                    error=str(exc),
                    level=40,  # logging.ERROR
                )
                raise
            span.set_attribute("http.status_code", response.status_code)

        duration_ms = (time.monotonic() - start) * 1000
        log_event(
            message=f"{request.method} {request.url.path}",
            request_id=request_id,
            duration_ms=duration_ms,
            status=str(response.status_code),
        )
        response.headers[REQUEST_ID_HEADER] = request_id
        return response
