"""Phase 28 — A2A server connection configuration.

Two real, standalone A2A servers are configured this phase, mirroring
Phase 27's exactly-one-representative-integration decision, extended to
the master file's own worked A2A example (InfraRenew Agent -> A2A ->
FinOps Agent -> Cloud Optimization Agent):

- `backend/a2a_servers/finops_agent_server.py` - the direct target of
  every InfraRenew-side call.
- `backend/a2a_servers/cloud_optimization_agent_server.py` - the second
  hop, called only by the FinOps Agent server itself, never directly
  by InfraRenew's own code (matching the master's own chain order).

Both are real, separate OS processes speaking real A2A/JSON-RPC over
real HTTP - no LLM anywhere, no real external credential (none exists
for a real FinOps/cloud-optimization provider), exactly like Phase 27's
storage-platform MCP server.
"""

from __future__ import annotations

import sys
from pathlib import Path

_SERVERS_DIR = Path(__file__).resolve().parents[2] / "a2a_servers"

# Fixed, high, unlikely-to-collide local ports - these are local-only
# subprocesses, never bound to 0.0.0.0, never reachable outside this
# machine/container.
FINOPS_AGENT_PORT = 8791
CLOUD_OPTIMIZATION_AGENT_PORT = 8792

FINOPS_AGENT_URL = f"http://127.0.0.1:{FINOPS_AGENT_PORT}/"
CLOUD_OPTIMIZATION_AGENT_URL = f"http://127.0.0.1:{CLOUD_OPTIMIZATION_AGENT_PORT}/"


def finops_agent_server_command() -> list[str]:
    """The exact subprocess command line used to start the real FinOps
    Agent server - `sys.executable` (never a hard-coded interpreter
    path) so this resolves correctly in a local dev venv, in CI, and
    inside a Docker container alike, exactly like Phase 27's
    `storage_platform_server_params()`."""
    return [sys.executable, str(_SERVERS_DIR / "finops_agent_server.py"), str(FINOPS_AGENT_PORT)]


def cloud_optimization_agent_server_command() -> list[str]:
    return [sys.executable, str(_SERVERS_DIR / "cloud_optimization_agent_server.py"), str(CLOUD_OPTIMIZATION_AGENT_PORT)]
