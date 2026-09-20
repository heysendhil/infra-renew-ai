"""Phase 28 — Agent-to-Agent (A2A) integration.

Mirrors `app/mcp/`'s structure exactly (Phase 27): `safety.py` (the
single-source-of-truth skill allowlist/denylist), `config.py`
(connection parameters for the two real, local A2A servers), `client.py`
(the deterministic client both InfraRenew's own code and the FinOps
Agent server's own internal hop are built on).
"""
