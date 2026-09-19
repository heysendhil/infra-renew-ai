"""Task 26.1 — Security headers review.

Confirms the standard, low-risk headers `SecurityHeadersMiddleware`
adds (app/security/security_headers.py) actually appear on real
responses through the full FastAPI middleware stack - a success
response, a 404, and a validation-error 422 - not just on the happy
path.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.main import app
from app.security.security_headers import SECURITY_HEADERS

pytestmark = [pytest.mark.security, pytest.mark.api]


@pytest.fixture()
def client(db_session: Session) -> TestClient:
    def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.pop(get_db, None)


def test_security_headers_present_on_a_successful_response(client: TestClient):
    response = client.get("/health")

    assert response.status_code == 200
    for name, value in SECURITY_HEADERS.items():
        assert response.headers.get(name) == value


def test_security_headers_present_on_a_404_response(client: TestClient):
    import uuid

    response = client.get(f"/assets/{uuid.uuid4()}")

    assert response.status_code == 404
    for name, value in SECURITY_HEADERS.items():
        assert response.headers.get(name) == value


def test_security_headers_present_on_a_422_validation_error_response(client: TestClient):
    response = client.get("/assets", params={"limit": -5})

    assert response.status_code == 422
    for name, value in SECURITY_HEADERS.items():
        assert response.headers.get(name) == value


def test_docs_page_still_loads_with_headers_present_no_csp_added(client: TestClient):
    # Confirms the deliberate decision not to add a Content-Security-
    # Policy (documented in security_headers.py's own docstring) - a
    # naive CSP would break Swagger UI's CDN-loaded assets; this test
    # would fail if a future change added one without re-verifying
    # /docs still renders.
    response = client.get("/docs")

    assert response.status_code == 200
    assert "Content-Security-Policy" not in response.headers
