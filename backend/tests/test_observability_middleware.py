"""Tests for ObservabilityMiddleware (Phase 21, Tasks 21.1/21.2) - the
request_id header and structured request-level logging, exercised
through a real FastAPI TestClient request against the real app."""

import io
import json
import re

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.main import app
from app.observability.logging_config import configure_logging
from app.observability.middleware import REQUEST_ID_HEADER

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.integration, pytest.mark.api]


UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")


@pytest.fixture()
def client(db_session: Session) -> TestClient:
    # Same override pattern as every other API test file (Phase 4) - a
    # DB-backed endpoint against the real, unconfigured SessionLocal
    # would raise a genuine connection error in this environment (no
    # live Postgres server), which is a real, different failure mode
    # from a clean "not found" 404 and would otherwise make
    # test_a_404_response_still_gets_a_request_id_and_a_logged_status
    # exercise the wrong scenario.
    def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.pop(get_db, None)


@pytest.fixture()
def log_stream():
    stream = io.StringIO()
    configure_logging(stream=stream)
    yield stream


def test_response_includes_a_generated_request_id_when_none_supplied(client: TestClient):
    response = client.get("/health")
    assert REQUEST_ID_HEADER in response.headers
    assert UUID_RE.match(response.headers[REQUEST_ID_HEADER])


def test_response_echoes_back_a_caller_supplied_request_id(client: TestClient):
    response = client.get("/health", headers={REQUEST_ID_HEADER: "caller-supplied-id"})
    assert response.headers[REQUEST_ID_HEADER] == "caller-supplied-id"


def test_request_emits_one_structured_log_line_with_request_id_and_status(
    client: TestClient, log_stream: io.StringIO
):
    response = client.get("/health", headers={REQUEST_ID_HEADER: "req-test-1"})

    records = [json.loads(line) for line in log_stream.getvalue().splitlines() if line.strip()]
    matching = [r for r in records if r.get("request_id") == "req-test-1"]
    assert len(matching) == 1
    assert matching[0]["status"] == str(response.status_code)
    assert matching[0]["agent"] is None
    assert matching[0]["investigation_id"] is None


def test_request_log_records_a_real_duration(client: TestClient, log_stream: io.StringIO):
    client.get("/health", headers={REQUEST_ID_HEADER: "req-test-2"})
    records = [json.loads(line) for line in log_stream.getvalue().splitlines() if line.strip()]
    matching = [r for r in records if r.get("request_id") == "req-test-2"]
    assert matching[0]["duration_ms"] >= 0


def test_a_404_response_still_gets_a_request_id_and_a_logged_status(client: TestClient, log_stream: io.StringIO):
    response = client.get("/assets/00000000-0000-0000-0000-000000000000", headers={REQUEST_ID_HEADER: "req-test-3"})
    assert response.status_code == 404
    assert response.headers[REQUEST_ID_HEADER] == "req-test-3"

    records = [json.loads(line) for line in log_stream.getvalue().splitlines() if line.strip()]
    matching = [r for r in records if r.get("request_id") == "req-test-3"]
    assert matching[0]["status"] == "404"
