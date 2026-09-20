"""Phase 28 — deterministic A2A client wrapper.

Genuinely connects to a real, local A2A server subprocess (either
`finops_agent_server.py` or, from that server's own internal hop,
`cloud_optimization_agent_server.py` - see `app/a2a/config.py`) via the
official `a2a-sdk`'s `ClientFactory` - real AgentCard discovery, real
JSON-RPC-over-HTTP `message/send`, never mocked. This module needs no
LLM at all, the exact same relationship Phase 27's `app/mcp/client.py`
has to its own MCP server.

`call_a2a_skill()` is the single, reusable, allowlist-and-retry-enforced
entry point every real A2A hop in this project goes through - both
InfraRenew's own deterministic entry point (`query_finops_advisory`,
below) and the FinOps Agent server's own internal call one hop further
to the Cloud Optimization Agent (see `a2a_servers/finops_agent_server.py`)
- so there is exactly one place this project's retry/timeout/redaction/
audit-logging policy is implemented, never two that could drift.
"""

from __future__ import annotations

import asyncio
import json
import time
from typing import Any

import httpx
from a2a.client import ClientFactory, create_text_message_object
from a2a.client.errors import A2AClientTimeoutError
from a2a.utils import get_message_text

from app.a2a.config import FINOPS_AGENT_URL
from app.a2a.safety import assert_skill_is_allowed
from app.observability.logging_config import log_event, redact_message
from app.observability.tracing import traced_span

A2A_CALL_TIMEOUT_SECONDS = 15

# Mirrors app/mcp/client.py's exact retry policy (Phase 27): a
# connection/timeout failure is plausibly transient and is retried,
# with a short linear backoff, up to this many total attempts. Never
# retries a DisallowedSkillError (a policy decision) or a malformed/
# non-JSON response (a deterministic failure a retry cannot fix).
A2A_MAX_ATTEMPTS = 3
# Exponential, capped backoff (base * 2**(attempt-1)) - bounded, never
# unbounded. An HTTP-level auth/authorization rejection from the remote
# agent surfaces as a2a's own A2AClientHTTPError (not an httpx
# transport error), is therefore non-retryable, and fails closed after
# exactly one attempt.
A2A_RETRY_BACKOFF_SECONDS = 0.2
A2A_MAX_BACKOFF_SECONDS = 2.0
A2A_MAX_RESPONSE_BYTES = 1_000_000
_RETRYABLE_EXCEPTION_TYPES = (httpx.HTTPError, TimeoutError, A2AClientTimeoutError)
# The a2a SDK wraps a network-level failure (connection refused, DNS,
# read timeout) in `A2AClientHTTPError(503, ...)` with the original
# `httpx.TransportError` as `__cause__`, so the wrapper alone cannot
# distinguish "server unreachable" (transient, retried) from "server
# answered 401/403" (deterministic, fails closed after one attempt).
# The cause can: an HTTP status rejection's cause is `httpx.HTTPStatusError`,
# which is deliberately not a `TransportError`.
_RETRYABLE_CAUSE_TYPES = (httpx.TransportError, TimeoutError)


def _is_retryable(exc: BaseException) -> bool:
    if isinstance(exc, _RETRYABLE_EXCEPTION_TYPES):
        return True
    if isinstance(exc.__cause__, _RETRYABLE_CAUSE_TYPES):
        return True
    sub_exceptions = getattr(exc, "exceptions", None)
    return bool(sub_exceptions) and any(_is_retryable(sub) for sub in sub_exceptions)


async def _send_async(url: str, payload: dict[str, Any]) -> dict[str, Any]:
    client = await ClientFactory.connect(url)
    message = create_text_message_object(content=json.dumps(payload))
    async for event in client.send_message(message):
        if hasattr(event, "parts"):  # a Message event (this project's servers never return a Task)
            text = get_message_text(event)
            if len(text.encode("utf-8")) > A2A_MAX_RESPONSE_BYTES:
                raise ValueError(f"A2A response exceeds the {A2A_MAX_RESPONSE_BYTES}-byte limit")
            try:
                return json.loads(text)
            except json.JSONDecodeError as exc:
                raise ValueError(f"A2A agent returned a non-JSON response body: {text!r}") from exc
    raise RuntimeError(f"A2A agent at {url!r} returned no Message event (only Task/status updates).")


async def call_a2a_skill_async(url: str, skill_id: str, **payload: Any) -> dict:
    """The async core every real A2A hop in this project shares -
    including the FinOps Agent server's own internal call to the Cloud
    Optimization Agent, which happens *inside* uvicorn's own running
    event loop and therefore cannot use `asyncio.run()` (a real bug
    found and fixed live: calling the sync `call_a2a_skill()` wrapper
    from inside an `AgentExecutor.execute()` raised `RuntimeError:
    asyncio.run() cannot be called from a running event loop`). Use
    this directly from async code; use `call_a2a_skill()` (below) from
    synchronous code (Tool `_run()` methods, tests, scripts).

    `skill_id` is allowlist-checked *before* any HTTP request is even
    made (`app/a2a/safety.py`) - this project's own code will never ask
    for a skill id outside that allowlist, so a `DisallowedSkillError`
    here indicates a real programming error, not a runtime condition,
    and is deliberately never swallowed. Any genuine connection/
    transport/protocol-level failure is caught and reported honestly as
    `evidence_available: False` - the same principle every Tool in this
    project has followed since Phase 5, never a fabricated value in its
    place.

    Always returns `{"evidence_available": bool, "result": <real data>
    | None, "error": <str> | None}`. `error`, when present, is passed
    through `redact_message()` before being returned - never only
    before being logged (see app/mcp/client.py's identical Phase 27
    fix for the same reasoning)."""
    assert_skill_is_allowed(skill_id)
    request_payload = {"skill": skill_id, **payload}

    with traced_span(f"a2a.call_skill.{skill_id}", attributes={"a2a.skill_id": skill_id, "a2a.url": url}):
        last_error: Exception | None = None
        for attempt in range(1, A2A_MAX_ATTEMPTS + 1):
            started = time.monotonic()
            try:
                data = await asyncio.wait_for(_send_async(url, request_payload), timeout=A2A_CALL_TIMEOUT_SECONDS)
            except Exception as exc:  # noqa: BLE001 - genuinely any transport/protocol failure is possible here
                if _is_retryable(exc):
                    last_error = exc
                    is_final_attempt = attempt == A2A_MAX_ATTEMPTS
                    log_event(
                        message=(
                            f"A2A skill call transient failure: server={url} skill={skill_id} "
                            f"attempt={attempt}/{A2A_MAX_ATTEMPTS} category=timeout_or_transport"
                        ),
                        agent=None,
                        task="a2a_call",
                        duration_ms=(time.monotonic() - started) * 1000,
                        status="error" if is_final_attempt else "retrying",
                        error=str(exc),
                        level=40 if is_final_attempt else 30,
                    )
                    if is_final_attempt:
                        break
                    await asyncio.sleep(min(A2A_RETRY_BACKOFF_SECONDS * 2 ** (attempt - 1), A2A_MAX_BACKOFF_SECONDS))
                    continue
                log_event(
                    message=f"A2A skill call failed: server={url} skill={skill_id} category=non_retryable",
                    agent=None,
                    task="a2a_call",
                    duration_ms=(time.monotonic() - started) * 1000,
                    status="error",
                    error=str(exc),
                    level=40,
                )
                return {"evidence_available": False, "result": None, "error": redact_message(str(exc))}
            else:
                log_event(
                    message=f"A2A skill call succeeded: server={url} skill={skill_id} attempt={attempt}/{A2A_MAX_ATTEMPTS}",
                    task="a2a_call",
                    duration_ms=(time.monotonic() - started) * 1000,
                    status="completed",
                )
                return {"evidence_available": True, "result": data, "error": None}

        return {"evidence_available": False, "result": None, "error": redact_message(str(last_error))}


def call_a2a_skill(url: str, skill_id: str, **payload: Any) -> dict:
    """Synchronous entry point for `call_a2a_skill_async()` - for use
    from synchronous code only (Tool `_run()` methods, tests, scripts).
    Never call this from inside an already-running event loop (e.g. an
    `AgentExecutor.execute()`); use `call_a2a_skill_async()` directly
    there instead - see that function's docstring."""
    return asyncio.run(call_a2a_skill_async(url, skill_id, **payload))


def query_finops_advisory(**payload: Any) -> dict:
    """InfraRenew's own deterministic entry point: calls the real,
    local FinOps Agent server (`finops_cost_advisory`), which itself
    genuinely calls the Cloud Optimization Agent server one hop further
    - the real InfraRenew Agent -> A2A -> FinOps Agent -> Cloud
    Optimization Agent chain the master file's Phase 28 names."""
    return call_a2a_skill(FINOPS_AGENT_URL, "finops_cost_advisory", **payload)
