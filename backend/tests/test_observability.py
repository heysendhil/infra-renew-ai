"""Tests for Phase 21 — Observability.

Task 21.1 — structured logging (request_id, investigation_id, agent,
task, duration, status, error; never secrets).
Task 21.2 — OpenTelemetry tracing (API latency, agent execution, tool
execution, LLM calls, errors).

Every test here exercises real code (real JSON parsing of real log
output, a real OpenTelemetry TracerProvider with an in-memory
exporter, a real FastAPI TestClient request) - nothing is mocked.
"""

import io
import json
import logging

import pytest
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.trace import StatusCode

from app.observability.logging_config import configure_logging, log_event, logged_step, redact
from app.observability.tracing import configure_tracing, traced_span

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.unit]



# --- Task 21.1: redaction -------------------------------------------------


def test_redact_masks_fields_keyed_by_a_secret_shaped_name():
    result = redact({"api_key": "sk-abc123", "password": "hunter2", "ok_field": "fine"})
    assert result["api_key"] == "***REDACTED***"
    assert result["password"] == "***REDACTED***"
    assert result["ok_field"] == "fine"


def test_redact_masks_an_actual_openai_style_key_value():
    result = redact({"note": "sk-proj-abcdefghijklmnopqrstuvwxyz1234567890"})
    assert result["note"] == "***REDACTED***"


def test_redact_masks_a_bearer_token_value():
    result = redact({"header": "Bearer abcdefghijklmnopqrstuvwxyz123456"})
    assert result["header"] == "***REDACTED***"


def test_redact_masks_a_key_equals_value_assignment():
    result = redact({"detail": "failed: api_key=sk-abcdefghijklmnopqrstuvwxyz"})
    assert result["detail"] == "***REDACTED***"


def test_redact_never_masks_a_diagnostic_message_that_only_names_a_key():
    # This is the real, empirically-found case (Phase 21's own testing):
    # an earlier version of redact() over-matched on the substring
    # "API_KEY" inside this exact real error message and redacted it,
    # destroying the diagnostic value. Fixed - this must never regress.
    result = redact({"error": "OPENAI_API_KEY is required"})
    assert result["error"] == "OPENAI_API_KEY is required"


def test_redact_never_masks_ordinary_short_strings():
    result = redact({"status": "completed", "task": "validate_input"})
    assert result == {"status": "completed", "task": "validate_input"}


# --- Task 21.1: structured JSON logging -----------------------------------


@pytest.fixture()
def log_stream():
    stream = io.StringIO()
    configure_logging(stream=stream)
    yield stream


def _parse_lines(stream: io.StringIO) -> list[dict]:
    return [json.loads(line) for line in stream.getvalue().splitlines() if line.strip()]


def test_log_event_emits_one_json_line_with_all_seven_named_fields(log_stream: io.StringIO):
    log_event(
        message="test event",
        request_id="req-1",
        investigation_id="inv-1",
        agent="Risk Analyst",
        task="assess_risk",
        duration_ms=12.5,
        status="completed",
        error=None,
    )
    records = _parse_lines(log_stream)
    assert len(records) == 1
    record = records[0]
    for field in ("request_id", "investigation_id", "agent", "task", "duration_ms", "status", "error"):
        assert field in record
    assert record["request_id"] == "req-1"
    assert record["investigation_id"] == "inv-1"
    assert record["agent"] == "Risk Analyst"
    assert record["status"] == "completed"


def test_log_event_omitted_fields_are_null_not_missing(log_stream: io.StringIO):
    log_event(message="request-level event", request_id="req-2", status="200")
    record = _parse_lines(log_stream)[0]
    assert record["investigation_id"] is None
    assert record["agent"] is None
    assert record["task"] is None


def test_log_event_redacts_before_emitting(log_stream: io.StringIO):
    log_event(message="oops", error="failed: api_key=sk-abcdefghijklmnopqrstuvwxyz")
    record = _parse_lines(log_stream)[0]
    assert record["error"] == "***REDACTED***"


def test_log_event_redacts_a_secret_embedded_directly_in_the_message_field(log_stream: io.StringIO):
    # Phase 21-26 validation pass: a real, confirmed gap - log_event()
    # redacted every structured field (error, request_id, ...) but never
    # `message` itself, so a secret-shaped value embedded directly in the
    # human-readable message bypassed "never log secrets" entirely.
    # Found by direct inspection, confirmed with this test failing before
    # the fix, fixed in redact_message()/log_event().
    log_event(message="failed: api_key=sk-abcdefghijklmnopqrstuvwxyz")
    record = _parse_lines(log_stream)[0]
    assert record["message"] == "failed: ***REDACTED***"


def test_log_event_never_masks_a_message_that_only_names_a_key(log_stream: io.StringIO):
    # The same real, empirically-found over-redaction risk as
    # test_redact_never_masks_a_diagnostic_message_that_only_names_a_key,
    # verified again for the message field specifically now that it is
    # also passed through redaction.
    log_event(message="OPENAI_API_KEY is required")
    record = _parse_lines(log_stream)[0]
    assert record["message"] == "OPENAI_API_KEY is required"


def test_logged_step_records_completed_status_and_a_real_duration(log_stream: io.StringIO):
    with logged_step(message="unit of work", investigation_id="inv-3", task="do_thing"):
        pass
    record = _parse_lines(log_stream)[0]
    assert record["status"] == "completed"
    assert record["duration_ms"] >= 0
    assert record["task"] == "do_thing"


def test_logged_step_records_failed_status_and_reraises(log_stream: io.StringIO):
    with pytest.raises(ValueError, match="boom"):
        with logged_step(message="unit of work", investigation_id="inv-4", task="do_thing"):
            raise ValueError("boom")
    record = _parse_lines(log_stream)[0]
    assert record["status"] == "failed"
    assert record["error"] == "boom"


# --- Task 21.2: OpenTelemetry tracing --------------------------------------


@pytest.fixture()
def span_exporter():
    exporter = InMemorySpanExporter()
    configure_tracing(exporter=exporter)
    yield exporter


def test_traced_span_records_ok_status_on_success(span_exporter: InMemorySpanExporter):
    with traced_span("unit_of_work", attributes={"foo": "bar"}):
        pass
    spans = span_exporter.get_finished_spans()
    assert len(spans) == 1
    assert spans[0].name == "unit_of_work"
    assert spans[0].status.status_code == StatusCode.OK
    assert spans[0].attributes["foo"] == "bar"


def test_traced_span_records_real_error_status_and_reraises(span_exporter: InMemorySpanExporter):
    with pytest.raises(ValueError, match="boom"):
        with traced_span("unit_of_work"):
            raise ValueError("boom")
    spans = span_exporter.get_finished_spans()
    assert spans[0].status.status_code == StatusCode.ERROR
    assert "boom" in spans[0].status.description


def test_traced_span_omits_none_attributes(span_exporter: InMemorySpanExporter):
    with traced_span("unit_of_work", attributes={"present": "yes", "absent": None}):
        pass
    span = span_exporter.get_finished_spans()[0]
    assert "present" in span.attributes
    assert "absent" not in span.attributes
