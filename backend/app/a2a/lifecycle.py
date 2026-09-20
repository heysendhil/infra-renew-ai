"""Phase 28 — starts and confirms readiness of the two real, local A2A
demo servers (FinOps Agent, Cloud Optimization Agent).

Unlike Phase 27's MCP server (a stdio subprocess, cheap enough to spawn
fresh for every single call), these are real, long-lived HTTP servers -
something has to actually start them once, alongside the rest of this
application, or every real request that reaches
`FinOpsAdvisoryTool`/`query_finops_advisory()` would genuinely,
correctly fail closed (`evidence_available: False`, never a crash) but
the Phase 28 capability would never actually work in a real deployment.

`ensure_a2a_servers_running()` is the single, shared implementation
both `app/main.py` (the real application) and `tests/conftest.py` (the
test suite) call - so there is exactly one, real, tested code path for
"start these servers if they are not already running," never two that
could silently diverge. Idempotent: if the ports are already bound
(e.g. a previous call in the same process, or a prior test run that
was not torn down), it reuses them rather than double-starting.
"""

from __future__ import annotations

import socket
import subprocess
import time

import httpx

from app.a2a.config import (
    CLOUD_OPTIMIZATION_AGENT_PORT,
    FINOPS_AGENT_PORT,
    cloud_optimization_agent_server_command,
    finops_agent_server_command,
)


def _port_is_open(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        return sock.connect_ex(("127.0.0.1", port)) == 0


def _wait_until_ready(port: int, *, timeout_seconds: float = 10.0) -> None:
    deadline = time.monotonic() + timeout_seconds
    url = f"http://127.0.0.1:{port}/.well-known/agent-card.json"
    while time.monotonic() < deadline:
        try:
            if httpx.get(url, timeout=0.5).status_code == 200:
                return
        except httpx.HTTPError:
            pass
        time.sleep(0.1)
    raise RuntimeError(f"A2A server on port {port} did not become ready within {timeout_seconds}s.")


def ensure_a2a_servers_running() -> list[subprocess.Popen]:
    """Starts the Cloud Optimization Agent server first (the FinOps
    Agent server's own internal hop depends on it being reachable),
    then the FinOps Agent server - only for whichever port is not
    already bound. Returns the list of `Popen` handles this call
    itself started (empty if both were already running) - callers that
    own the process lifetime (e.g. a test session) can use these to
    tear down cleanly; `app/main.py` deliberately does not, since these
    child processes exit with the container/process group when the
    real application stops, exactly like any other subprocess a single-
    container deployment starts."""
    started: list[subprocess.Popen] = []
    for port, command in (
        (CLOUD_OPTIMIZATION_AGENT_PORT, cloud_optimization_agent_server_command()),
        (FINOPS_AGENT_PORT, finops_agent_server_command()),
    ):
        if not _port_is_open(port):
            started.append(subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        _wait_until_ready(port)
    return started
