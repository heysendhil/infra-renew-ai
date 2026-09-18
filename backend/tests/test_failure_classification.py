"""Tests for Task 22.1's failure classification ("External quota
failures must be distinguished from application failures").

Constructs real instances of the real, installed `openai` package's
exception classes (the same classes CrewAI's LLM layer raises/re-raises
for genuine provider-side failures - confirmed in Phase 17's manual
investigation) - no network call is made in these tests (that would be
a live-network-dependent test, deliberately not automated, per
Phase 17's documented decision), but the exception TYPES classified
here are real, not invented stand-ins.
"""

import httpx
import openai
import pytest

from app.observability.failure_classification import classify_crew_failure

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.unit]


def _api_error(cls, status_code: int) -> Exception:
    request = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
    response = httpx.Response(status_code, request=request)
    return cls("simulated", response=response, body=None)


def test_a_local_configuration_error_is_classified_as_application_error():
    # This is the actual, real, reproducible exception every test in
    # this environment observes (no LLM API key configured) - a plain
    # ValueError raised locally, before any network call is attempted.
    result = classify_crew_failure(ValueError("OPENAI_API_KEY is required"))
    assert result == "application_error"


def test_a_rate_limit_error_is_classified_as_external_quota_error():
    exc = _api_error(openai.RateLimitError, 429)
    assert classify_crew_failure(exc) == "external_quota_error"


def test_an_authentication_error_is_classified_as_external_api_error():
    # The real exception type Phase 17's manual investigation observed
    # when a deliberately-invalid API key was supplied (a genuine
    # network round-trip to OpenAI's API, rejected with HTTP 401).
    exc = _api_error(openai.AuthenticationError, 401)
    assert classify_crew_failure(exc) == "external_api_error"


def test_a_connection_error_is_classified_as_external_api_error():
    request = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
    exc = openai.APIConnectionError(request=request)
    assert classify_crew_failure(exc) == "external_api_error"


def test_a_timeout_error_is_classified_as_external_api_error():
    exc = openai.APITimeoutError(request=httpx.Request("POST", "https://api.openai.com/v1/chat/completions"))
    assert classify_crew_failure(exc) == "external_api_error"


def test_an_internal_server_error_is_classified_as_external_api_error():
    exc = _api_error(openai.InternalServerError, 500)
    assert classify_crew_failure(exc) == "external_api_error"


def test_an_unrecognized_exception_type_defaults_to_application_error():
    # Never guesses - anything not a known external-API exception type
    # is conservatively classified as an application error.
    assert classify_crew_failure(RuntimeError("something else entirely")) == "application_error"
    assert classify_crew_failure(KeyError("missing")) == "application_error"
