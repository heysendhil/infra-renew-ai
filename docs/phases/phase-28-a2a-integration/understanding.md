# Phase 28 — V2 A2A

_Status: **COMPLETE — implemented, following the user's explicit direction to build the master file's literal Phase 28 requirement (Agent-to-Agent protocol), not the alternate "production hardening" description initially proposed for this round. A real, two-hop A2A chain (InfraRenew Agent -> A2A -> FinOps Agent -> Cloud Optimization Agent) is built, tested, and wired into the existing Cost Optimization Agent.**_

## Purpose

Phase 28 (V2 A2A) is defined in `INFRARENEW_AI_CLAUDE_CODE_TASKS.md` under "# Phase 28 — V2 A2A". Its **entire, verbatim** text is:

```
# Phase 28 — V2 A2A

Only after MCP and V1 are stable.

Example:
InfraRenew Agent
-> A2A
-> FinOps Agent
-> Cloud Optimization Agent

No autonomous financial or production actions.

STOP.
```

Like Phase 27, this is a single, unnumbered prose block with no Task 28.1/28.2 breakdown — none is invented here, per this project's own "do not invent tasks" rule.

**A genuine scope conflict was resolved before implementation began**: the execution instructions for this round described "Phase 28" as a production-hardening pass (rate limiting, retries, TLS, observability, failure isolation) reusing Phase 21-26 capabilities, explicitly with no new agents. That description does not match the master file's own Phase 28 text above, which specifically names a new protocol (A2A) and two new, named agents (FinOps Agent, Cloud Optimization Agent) that do not exist anywhere in this project's 10-agent Crew. Per this project's own rule that the master task file is the source of truth, this conflict was surfaced to the user directly (not guessed at) via an explicit choice; the user selected **the master's literal A2A requirement**. This document implements that choice.

Extracting exactly what the master file specifies:

- **Purpose** (implied): demonstrate agent-to-agent delegation - InfraRenew's own system consulting an external agent (FinOps), which itself consults a second, further external agent (Cloud Optimization) - for advisory cost-optimization evidence, additional to what this project's own internal Tools already compute.
- **Dependency**: "Only after MCP and V1 are stable" - satisfied: MCP (Phase 27) is implemented, tested (800/800 passing at the time Phase 27's own regression concluded), and committed; V1 approval was already given explicitly ("I approve V1 and authorize implementation of Phases 27-29").
- **Architecture**: exactly the three-hop chain named - InfraRenew Agent -> A2A -> FinOps Agent -> Cloud Optimization Agent. Not a single hop (unlike Phase 27's one external system) - a genuine two-hop delegation.
- **Constraint**: "No autonomous financial or production actions" - the single, explicit acceptance criterion, mirroring Phase 27's "all tools must be read-only initially."
- **External systems involved**: two new, named roles (FinOps Agent, Cloud Optimization Agent) - no real FinOps/cloud-cost-optimization provider credentials exist anywhere in this project's history, so (mirroring Phase 27's own "no real credentials exist" resolution) both are built as real, standalone, local demo servers with a small, hardcoded, simulated dataset - never invented as real external accounts.

## MCP and V1 Stability — Verified Directly

- **MCP (Phase 27)**: implemented, tested (45 new tests, 800/800 full regression passing, 0 failures), Docker-build-validated, committed as `5a63224 phase 27: implement read-only MCP integrations`. Stable by this project's own established definition (a phase's own full Build -> Test -> Evaluate cycle completing with the full regression suite passing and zero regressions).
- **V1**: the user has explicitly stated "I approve V1 and authorize implementation of Phases 27-29" - the same statement that authorized Phase 27.

Both of Phase 28's own named prerequisites are met.

## Architecture — What Was Actually Built

```
Existing (unchanged):                     New (Phase 28):
Cost Optimization Agent ──tools=[Cost      backend/a2a_servers/finops_agent_server.py
                          OptimizationTool,    (a REAL, standalone A2A server process -
                          FinOpsAdvisory        official `a2a-sdk`, JSON-RPC-over-HTTP,
                          Tool] ────────┐       1 read-only skill - ALSO a real A2A
                                        │       CLIENT to the server below, genuinely
                                        │       chaining one hop further)
                                        ▼
                          app/tools/finops_advisory_tool.py           │
                             (a normal CrewAI BaseTool, same shape         ▼
                              as every existing Tool)              backend/a2a_servers/
                                        │                     cloud_optimization_agent_server.py
                                        ▼                        (a second REAL, standalone A2A
                              app/a2a/client.py                   server process, 1 read-only
                    (deterministic, no-LLM-needed: real          skill, a small independent
                     AgentCard discovery, real JSON-RPC/HTTP     simulated dataset)
                     message/send, allowlist-enforced, real
                     retry/backoff, never raises uncaught)
                                        │
                                        ▼
                              app/a2a/safety.py
                    (single source of truth allowlist/denylist -
                     used at BOTH real hops of the chain: InfraRenew's
                     own call into FinOps, and FinOps's own internal
                     call into Cloud Optimization)
```

This is a genuine, real, two-hop protocol chain - not a single call relabeled. `finops_agent_server.py` is simultaneously an A2A **server** (to InfraRenew's own client) and an A2A **client** (to the Cloud Optimization Agent server), exactly matching the master's own three-node diagram. Both hops go through the identical `app/a2a/client.py` policy layer (allowlist, retry/backoff, timeout, secret redaction, audit logging), so a failure or malicious/malformed response at either hop is handled exactly as safely as at the other - a stronger, more uniform security posture than Phase 27 needed (which had only one hop).

**Why HTTP, unlike Phase 27's stdio MCP server**: A2A is fundamentally an HTTP-based protocol (JSON-RPC over HTTP, with a live `/.well-known/agent-card.json` discovery endpoint) - this project uses the real, official `a2a-sdk` (the same package `crewai`'s own optional `a2a` extra depends on, `a2a-sdk~=0.3.10`) directly, mirroring exactly how Phase 27 used the raw `mcp` SDK directly for its own server, reserving CrewAI's own `A2AServerConfig`/`A2AClientConfig` helpers (which assume an LLM-backed CrewAI `Agent`/`Crew` behind the protocol) for a future live-LLM path, never required for the deterministic path this phase fully tests.

**Deterministic, no LLM anywhere in either new server**: the A2A protocol does not require an LLM behind an "agent" - it only requires implementing the protocol (`a2a.server.agent_execution.AgentExecutor`, a plain Python class with `execute()`/`cancel()`). Both `FinOpsAdvisoryExecutor` and `CloudOptimizationAdvisoryExecutor` are plain, deterministic Python logic over a small, hardcoded, independent dataset - the exact same "V1/V2 uses simulated infrastructure data only" principle Phase 27's MCP server already established, applied here to this project's second and third external-system integrations.

**A real architectural bug found and fixed during development, before any test was written**: `finops_agent_server.py`'s own internal call to the Cloud Optimization Agent runs *inside* uvicorn's own running asyncio event loop (since `AgentExecutor.execute()` is itself `async`). The first version called the synchronous `call_a2a_skill()` wrapper (which itself calls `asyncio.run()`) from inside that already-running loop, and failed live with `RuntimeError: asyncio.run() cannot be called from a running event loop`. Fixed by splitting the client into an async core (`call_a2a_skill_async()`, used directly by the FinOps server's own internal hop) and a synchronous wrapper (`call_a2a_skill()`, used by every synchronous caller - Tool `_run()` methods, tests, scripts) - see `app/a2a/client.py`'s module docstring.

**A second real gap found and fixed, going beyond what a passing test suite alone would have caught**: unlike Phase 27's MCP server (spawned fresh, cheaply, per call - no persistent process needed), these are real, long-lived HTTP servers. Nothing in the originally-planned design would have started them in a real deployment - every real request would have genuinely, correctly failed closed (`evidence_available: False`, never a crash) but the capability would never actually have worked outside the test suite. Fixed with `app/a2a/lifecycle.py`'s `ensure_a2a_servers_running()` - a single, shared, idempotent implementation both the real application (`app/main.py`, called unconditionally at import time, mirroring the existing `configure_logging()`/`configure_tracing()` convention) and the test suite (`tests/conftest.py`'s session-scoped `_a2a_servers` fixture) call, so there is exactly one, real, tested code path for "these servers are running," never two that could silently diverge between test and production behavior.

**Two independent consumption paths, matching this project's established "deterministic layer fully tested, live-LLM layer honestly untested" pattern (Phases 6-16, and Phase 27)**:

1. **Deterministic path (fully tested this phase, no LLM anywhere)**: `FinOpsAdvisoryTool._run()` -> `app/a2a/client.py`'s `query_finops_advisory()` -> a real HTTP call to the real, local FinOps Agent server -> that server's own real HTTP call to the real, local Cloud Optimization Agent server -> real data back through both hops. Directly, live-verified (see `test.md`).
2. **Live-LLM path (structurally wired, honestly untested - no API key, same as every agent capability since Phase 6)**: the Cost Optimization Agent's `tools=[CostOptimizationTool(), FinOpsAdvisoryTool()]` - during a real `crew.kickoff()`, the LLM would decide when to call it. That call still fails with the same, real, established `ValueError("OPENAI_API_KEY is required")` this project has observed since Phase 17 - never fabricated as succeeding.

**Authorization/security, as built**: no new FastAPI endpoint - the new Tool executes only inside the existing Flow, triggered via the already-authorized `POST /renewals/investigate` (Phase 23's role gate already covers it). A2A responses are treated as untrusted external content: the master file's own exact Task 23.1 sentence is planted as a real field value on the real Cloud Optimization Agent server and confirmed, live, through the real two-hop chain, to return as inert data with no unauthorized action resulting - see `test.md`.

**"No autonomous financial or production actions" - enforced at three independent layers**, mirroring Phase 27's exact read-only enforcement design:
1. A static allowlist (`ALLOWED_SKILL_IDS`) - only `finops_cost_advisory` and `cloud_cost_optimization_advisory` may ever be requested, at either hop.
2. A denylist pattern matching financial/production-mutating verbs (`purchase`, `charge`, `invoice`, `pay`, `transfer`, `approve`, `execute`, `deploy`, `provision`, `terminate`, `migrate`, `resize`, `scale`, and Phase 27's own infrastructure-mutation verbs) - independent of the allowlist, defense in depth.
3. Structurally: the advisory is surfaced only as additional `evidence`/`finops_advisory` fields on `RenewalRecommendationTool`'s output - it can never change a `total_cost` figure (`CostOptimizationTool`'s own arithmetic, Phase 13, untouched) or `recommended_next_action`/`selected_option` (both hard, code-enforced invariants, unchanged since Phase 13/14) - proven directly by a dedicated test that the deterministic cost figures are byte-for-byte identical whether or not the advisory is available (see `test.md`).

## Integration-Boundary Hardening and Retry Classification (Final Validation Follow-up)

A hardening round added bounded exponential backoff, a response-size cap, and structured audit metadata (server, skill, attempt, duration, error category) to the A2A and MCP clients, plus `tests/test_integration_hardening.py`. Live failure injection (A2A servers killed in the running container) confirmed the intended isolation: the investigation still completes, `finops_advisory_available` becomes `False`, human approval stays required, and the database is untouched.

The same run exposed a classification defect. `a2a-sdk` wraps a network failure (connection refused, DNS, read timeout) as `A2AClientHTTPError(503)` with the original `httpx.TransportError` as `__cause__`, while a genuine HTTP 401/403 is the same wrapper with an `httpx.HTTPStatusError` cause. The wrapper alone cannot tell them apart, so the retry classifier must inspect the cause: transport failures are transient (retried, audited as `category=timeout_or_transport`), status rejections are deterministic (fail closed after one attempt). This is the intended taxonomy and matches Phase 27's MCP client; the code had not implemented it and was corrected. See `test.md` and `docs/PHASE_28_FINAL_EVALUATION.md`.

## Consistency With Existing Architecture Documentation

No conflict with `docs/architecture.md`, `docs/security-architecture.md`, or `docs/human-in-the-loop.md` - the new capability adds only additional, advisory evidence, never a new path to an executed action, exactly like Phase 27. `docs/agents.md`'s Cost Optimization Agent row has been updated to reflect the new tool.

## Scope

Implemented: two real, standalone A2A servers (FinOps Agent, Cloud Optimization Agent), the real deterministic client + safety layer (`app/a2a/`), the new Tool, the Cost Optimization Agent extension, the advisory wiring into `RenewalRecommendationTool`, the shared server-lifecycle module used by both the app and the test suite, a Dockerfile fix (copying the new server scripts into the image, learning Phase 27's exact "copy after `pip install`" lesson), all tests, and this documentation.

## Out of Scope

Any change to `INFRARENEW_AI_CLAUDE_CODE_TASKS.md`. Any real FinOps/cloud-provider account or credential (none exists). Phase 29 (Predictive Renewal Intelligence) - not started this round.

## Dependencies

Phase 27 (MCP Integration) - commit `5a63224` - and all phases before it. The user's explicit "I approve V1 and authorize implementation of Phases 27-29" statement. The user's explicit resolution of the Phase 28 scope conflict (master's literal A2A, not the alternate hardening description).

## Future Considerations

If a future phase adds a real LLM API key, the live-LLM path (the Cost Optimization Agent's live use of `FinOpsAdvisoryTool` during a real `crew.kickoff()`) becomes meaningfully testable for the first time. If real credentials for an actual FinOps/cloud-cost-optimization provider ever become available, the same architecture (a real A2A client, `app/a2a/safety.py`'s allowlist pattern, the deterministic-client-plus-live-LLM-path split) generalizes directly - only the server URL and dataset would need to change, not the design.
