"""Phase 27 — MCP server connection configuration.

One real, representative MCP server is configured this phase: a storage
platform stand-in (`backend/mcp_servers/storage_platform_server.py` — see
that module's own docstring for why storage platforms, and why a
stand-in, not a real cloud account, since no real credentials exist for
any of the master file's six "potential" categories).

`storage_platform_server_params()` is used directly by the deterministic
client (`app/mcp/client.py`) via the raw `mcp` SDK — no LLM involved.
`build_storage_platform_mcp_server_config()` builds CrewAI's own
`MCPServerStdio` config for the live-LLM `Agent(mcps=[...])` path
(structurally wired this phase; genuinely untested without a live LLM API
key, exactly like every other agent capability since Phase 6).
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING

from app.mcp.safety import ALLOWED_TOOL_NAMES

if TYPE_CHECKING:
    from crewai.mcp import MCPServerStdio

_SERVER_SCRIPT = str(Path(__file__).resolve().parents[2] / "mcp_servers" / "storage_platform_server.py")


def storage_platform_server_params() -> dict[str, object]:
    """Raw stdio connection parameters (command/args) — the exact
    subprocess `app/mcp/client.py`'s real `ClientSession` connects to.
    Uses `sys.executable` (never a hard-coded path) so this resolves
    correctly in a local dev venv, in CI, and inside a Docker container
    alike."""
    return {"command": sys.executable, "args": [_SERVER_SCRIPT]}


def build_storage_platform_mcp_server_config() -> "MCPServerStdio":
    """CrewAI's own `MCPServerStdio` config, with this project's
    allowlist applied via CrewAI's built-in `create_static_tool_filter` —
    for the live-LLM `Agent(mcps=[...])` path only."""
    from crewai.mcp import MCPServerStdio, create_static_tool_filter

    params = storage_platform_server_params()
    return MCPServerStdio(
        command=str(params["command"]),
        args=list(params["args"]),  # type: ignore[arg-type]
        tool_filter=create_static_tool_filter(allowed_tool_names=sorted(ALLOWED_TOOL_NAMES)),
    )
