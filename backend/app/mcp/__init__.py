"""Phase 27 — MCP (Model Context Protocol) integration.

`safety.py` — the single source of truth allowlist/read-only enforcement,
shared by both consumption paths described in `client.py`'s docstring.
`config.py` — connection configuration for the one real, representative MCP
server this phase builds (a storage platform stand-in, see
`backend/mcp_servers/storage_platform_server.py`).
`client.py` — a deterministic, no-LLM-needed client wrapper, directly
testable exactly like every other Tool's underlying logic since Phase 5.
"""
