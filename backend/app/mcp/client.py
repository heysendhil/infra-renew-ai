"""Phase 27 — deterministic MCP client wrapper.

Genuinely connects to the real, local `storage_platform_server.py`
subprocess (see that module's docstring) via the official `mcp` Python
SDK's stdio transport and `ClientSession` — real JSON-RPC over a real pipe,
never mocked. This module needs no LLM at all, exactly like `RAGTool`'s
`search_knowledge()` (Phase 11) is deterministic-testable independent of
the Knowledge/RAG Agent's live reasoning — `query_storage_platform()` is
the equivalent deterministic entry point for Phase 27's MCP capability,
consumed directly by `app/tools/external_storage_platform_tool.py`.

Every call is independently allowlist-checked twice: once against the
tool name this module is about to ask for (before any subprocess/network
activity happens at all), and again against the real, live
`readOnlyHint` the connected server actually declares for that tool once
discovered — see `app/mcp/safety.py`.
"""

from __future__ import annotations

import asyncio
import json
import time
from typing import Any

import anyio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from app.mcp.config import storage_platform_server_params
from app.mcp.safety import DisallowedToolError, assert_tool_is_allowed
from app.observability.logging_config import log_event, redact_message
from app.observability.tracing import traced_span

MCP_CALL_TIMEOUT_SECONDS = 15

# A connection/subprocess-start failure or a timeout is plausibly transient
# (e.g. the OS was briefly under load when spawning the server subprocess);
# retried, with a short linear backoff, up to this many total attempts.
# Never retries a DisallowedToolError (a policy decision, not a transient
# condition) or a tool-level error the real server itself reported (a
# deterministic result that a retry cannot change).
MCP_MAX_ATTEMPTS = 3
MCP_RETRY_BACKOFF_SECONDS = 0.2
_RETRYABLE_EXCEPTION_TYPES = (OSError, TimeoutError, anyio.BrokenResourceError)


def _is_retryable(exc: BaseException) -> bool:
    """A subprocess-start failure (`OSError`, e.g. a bad command) or a
    timeout is retryable. Confirmed live: `asyncio.wait_for`'s
    `TimeoutError` inside `stdio_client`/`ClientSession`'s real anyio
    task group does not propagate bare - it arrives wrapped in an
    `ExceptionGroup`/`BaseExceptionGroup` (Python 3.11 structured
    concurrency) around an `anyio.BrokenResourceError`, never as a plain
    `TimeoutError` - so this recurses into `.exceptions` rather than
    only checking the outer exception's type."""
    if isinstance(exc, _RETRYABLE_EXCEPTION_TYPES):
        return True
    sub_exceptions = getattr(exc, "exceptions", None)
    return bool(sub_exceptions) and any(_is_retryable(sub) for sub in sub_exceptions)


def _parse_tool_result_content(content: list) -> Any:
    """A real MCP tool result's `content` is a list of content items (one
    `TextContent` per item, per the MCP spec) — a dict-returning tool
    produces exactly one item; a list-returning tool produces one item
    *per list element* (confirmed live against the real server: `mcp`'s
    `structuredContent` field proved inconsistently populated across the
    two - `None` for the dict-returning tool, populated for the
    list-returning one - so this reconstructs the real result directly
    and uniformly from `content` instead of relying on it)."""
    parsed = [json.loads(item.text) if hasattr(item, "text") else item for item in content]
    if len(parsed) == 1:
        return parsed[0]
    return parsed


async def _call_tool_async(server_params: dict[str, Any], tool_name: str, arguments: dict[str, Any]) -> Any:
    params = StdioServerParameters(command=str(server_params["command"]), args=list(server_params["args"]))
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await asyncio.wait_for(session.initialize(), timeout=MCP_CALL_TIMEOUT_SECONDS)

            discovered = await asyncio.wait_for(session.list_tools(), timeout=MCP_CALL_TIMEOUT_SECONDS)
            matching = next((t for t in discovered.tools if t.name == tool_name), None)
            if matching is None:
                raise DisallowedToolError(f"The connected MCP server does not advertise a tool named {tool_name!r}.")
            live_read_only_hint = matching.annotations.readOnlyHint if matching.annotations else None
            assert_tool_is_allowed(tool_name, read_only_hint=live_read_only_hint)

            result = await asyncio.wait_for(session.call_tool(tool_name, arguments), timeout=MCP_CALL_TIMEOUT_SECONDS)
            if result.isError:
                raise RuntimeError(f"MCP tool {tool_name!r} reported an error: {result.content!r}")
            if not result.content:
                return None
            return _parse_tool_result_content(result.content)


def query_storage_platform(tool_name: str, **arguments: Any) -> dict:
    """Genuinely calls the real local storage-platform MCP server's
    `tool_name` tool with `arguments`, real JSON-RPC over a real stdio
    subprocess. `tool_name` is allowlist-checked *before* any subprocess
    is even started (`app/mcp/safety.py`) — this project's own code will
    never ask for a tool name outside that allowlist, so a
    `DisallowedToolError` here indicates a real programming error, not a
    runtime condition, and is deliberately never swallowed. Any genuine
    connection/transport/tool-level failure is caught and reported
    honestly as `evidence_available: False` — the same principle every
    Tool in this project has followed since Phase 5, never a fabricated
    value in its place.

    Always returns `{"evidence_available": bool, "result": <real data> |
    None, "error": <str> | None}` — a fixed, uniform envelope regardless
    of whether the underlying MCP tool returns a dict or a list, so
    callers never need to guess the shape. `error`, when present, is
    passed through `redact_message()` before being returned — never only
    before being logged — since a caller may surface this string
    further (e.g. in an agent's evidence output), not only write it to
    the log this project already redacts (Task 21.1)."""
    assert_tool_is_allowed(tool_name)

    with traced_span(f"mcp.call_tool.{tool_name}", attributes={"mcp.tool_name": tool_name}):
        last_error: Exception | None = None
        for attempt in range(1, MCP_MAX_ATTEMPTS + 1):
            try:
                data = asyncio.run(_call_tool_async(storage_platform_server_params(), tool_name, dict(arguments)))
            except DisallowedToolError:
                raise
            except Exception as exc:  # noqa: BLE001 - genuinely any transport/tool failure is possible here
                if _is_retryable(exc):
                    last_error = exc
                    is_final_attempt = attempt == MCP_MAX_ATTEMPTS
                    log_event(
                        message=f"MCP tool call transient failure: {tool_name} (attempt {attempt}/{MCP_MAX_ATTEMPTS})",
                        agent=None,
                        task="mcp_call",
                        status="error" if is_final_attempt else "retrying",
                        error=str(exc),
                        level=40 if is_final_attempt else 30,
                    )
                    if is_final_attempt:
                        break
                    time.sleep(MCP_RETRY_BACKOFF_SECONDS * attempt)
                    continue
                log_event(
                    message=f"MCP tool call failed: {tool_name}",
                    agent=None,
                    task="mcp_call",
                    status="error",
                    error=str(exc),
                    level=40,
                )
                return {"evidence_available": False, "result": None, "error": redact_message(str(exc))}
            else:
                log_event(message=f"MCP tool call succeeded: {tool_name}", task="mcp_call", status="completed")
                return {"evidence_available": True, "result": data, "error": None}

        return {"evidence_available": False, "result": None, "error": redact_message(str(last_error))}
