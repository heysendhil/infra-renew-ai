"""Task 26.1 — Security headers.

Adds the standard, low-risk response headers every request should
carry, regardless of route: `X-Content-Type-Options` (stops a browser
from MIME-sniffing a response into something more dangerous than its
declared type), `X-Frame-Options`/`frame-ancestors` (stops this API's
JSON/docs responses from being framed by another site - clickjacking
defense), `Referrer-Policy` (never leaks this API's URLs, which can
contain resource IDs, to a third-party `Referer` header), and a
restrictive `Permissions-Policy` (this API grants no browser feature
by default).

Deliberately does **not** add a `Content-Security-Policy`: FastAPI's
`/docs` (Swagger UI) loads its JS/CSS from a CDN and uses inline
styles - a naive default-src CSP would break it, and tuning one
correctly requires live, in-browser verification this environment
cannot perform (no browser automation is authorized for V1). This is
a deliberate, disclosed scope decision, not an oversight - see
docs/phases/phase-26-production-readiness/understanding.md.
"""

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

SECURITY_HEADERS: dict[str, str] = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "geolocation=(), microphone=(), camera=()",
}


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        response = await call_next(request)
        for name, value in SECURITY_HEADERS.items():
            response.headers[name] = value
        return response
