"""Crew/LLM failure classification (Task 22.1: "External quota failures
must be distinguished from application failures").

Classifies a real exception raised by `crew.kickoff()` into one of
three categories:

- `"application_error"` - a local, pre-network-call problem (e.g. no
  LLM API key configured at all - the real, reproducible failure this
  entire environment has produced since Phase 17: a plain
  `ValueError("OPENAI_API_KEY is required")`, raised by CrewAI/its LLM
  layer before any HTTP request is attempted).
- `"external_quota_error"` - the request reached the provider and was
  rejected specifically for rate-limit/quota reasons
  (`openai.RateLimitError`).
- `"external_api_error"` - the request reached the provider (or the
  network layer to it) and failed for some other external reason
  (authentication rejected, connection/timeout, provider-side error).

`crewai`'s LLM layer is built on the `openai` Python package's client
and re-raises (or is itself raised as) `openai`'s own exception
hierarchy for genuine provider-side failures - confirmed directly in
this session (Phase 17's manual investigation: a deliberately-invalid
API key produced a real `openai.AuthenticationError` after an actual
network round-trip to OpenAI's API, distinct from the local
`ValueError` this environment's absent-key case always produces).
Classification here is against that real, installed package's real
exception classes - never invented exception types.
"""

from typing import Literal

import openai

FailureCategory = Literal["application_error", "external_quota_error", "external_api_error"]

# Every one of these classes represents a failure that only occurs
# AFTER a real network round-trip to the LLM provider was attempted -
# i.e. a genuinely external failure, never a local configuration issue.
EXTERNAL_API_ERROR_TYPES: tuple[type[Exception], ...] = (
    openai.AuthenticationError,
    openai.APIConnectionError,
    openai.APITimeoutError,
    openai.InternalServerError,
    openai.APIStatusError,
    openai.PermissionDeniedError,
)


def classify_crew_failure(exc: Exception) -> FailureCategory:
    """Never guesses - an exception type not covered by
    `EXTERNAL_API_ERROR_TYPES`/`RateLimitError` is always classified as
    `"application_error"`, the conservative default (this environment's
    real, reproducible failure - a bare `ValueError` - falls here)."""
    if isinstance(exc, openai.RateLimitError):
        return "external_quota_error"
    if isinstance(exc, EXTERNAL_API_ERROR_TYPES):
        return "external_api_error"
    return "application_error"
