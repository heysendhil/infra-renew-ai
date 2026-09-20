"""Phase 27 — MCP tool safety controls.

Per `INFRARENEW_AI_CLAUDE_CODE_TASKS.md` Phase 27: "All tools must be
read-only initially." This is enforced technically, in three independent
layers, not merely assumed because the server we happen to be talking to
only implements read-only tools today:

1. A static allowlist (`ALLOWED_TOOL_NAMES`) — only these exact, pre-reviewed
   tool names may ever be called. Nothing is dynamically invoked just
   because a connected MCP server happens to advertise it (the real risk a
   compromised/malicious MCP server represents — see
   `docs/phases/phase-27-mcp-integration/understanding.md`'s security
   review).
2. A denylist pattern matching common write/mutating verbs, independent of
   the allowlist — a defense-in-depth check that would also catch a
   allowlisted-by-mistake tool name that looks write-capable.
3. The MCP protocol's own `readOnlyHint`/`destructiveHint` tool annotations
   (a real, spec-native mechanism — see `mcp.types.ToolAnnotations`),
   checked against whatever the connected server actually, live declares
   for a tool — not only what this module assumes about it in advance.

`assert_tool_is_allowed` is the single function both the deterministic
client (`app/mcp/client.py`) and the live-LLM Agent path
(`app/mcp/config.py`'s `create_static_tool_filter`) are built on, so there
is exactly one place this policy is defined, never two that could drift.
"""

from __future__ import annotations

import re

ALLOWED_TOOL_NAMES: frozenset[str] = frozenset({"list_monitored_arrays", "get_storage_utilization"})

_WRITE_LIKE_TOOL_NAME_PATTERN = re.compile(
    r"(?:^|_)("
    r"create|update|delete|remove|write|set|purchase|renew|approve|reject|send|execute|modify|"
    r"patch|put|post|start|stop|restart|remediate|provision|deploy|terminate|rotate"
    r")(?:_|$)",
    re.IGNORECASE,
)


class DisallowedToolError(RuntimeError):
    """Raised when an MCP tool call is rejected by this project's own
    safety policy — independent of, and never overridden by, whatever the
    connected MCP server itself claims to offer."""


def assert_tool_is_allowed(tool_name: str, *, read_only_hint: bool | None = None) -> None:
    if tool_name not in ALLOWED_TOOL_NAMES:
        raise DisallowedToolError(
            f"MCP tool {tool_name!r} is not on the allowlist ({sorted(ALLOWED_TOOL_NAMES)})."
        )
    if _WRITE_LIKE_TOOL_NAME_PATTERN.search(tool_name):
        raise DisallowedToolError(
            f"MCP tool {tool_name!r} looks write-capable by name - refusing per Task 27's "
            "read-only-initially constraint."
        )
    if read_only_hint is False:
        raise DisallowedToolError(
            f"MCP tool {tool_name!r} explicitly declares readOnlyHint=False on the connected "
            "server - refusing, regardless of its name or allowlist status."
        )
