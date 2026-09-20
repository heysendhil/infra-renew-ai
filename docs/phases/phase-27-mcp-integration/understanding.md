# Phase 27 — V2 MCP Integration

_Status: **COMPLETE — implemented, following a dedicated readiness review (whose findings are preserved below, since they remain accurate) after the user explicitly stated: "I approve V1 and authorize implementation of Phases 27–29." A real, standalone MCP server and a real, deterministic MCP client are built, tested, and wired into the existing Capacity Agent; a real, deterministic conflict-detection path reuses Phase 23.3's exact, unmodified message. Phase 28/29 are explicitly NOT started this round — see "Sequencing" below.**_

## Purpose

Phase 27 (V2 MCP Integration) is defined in `INFRARENEW_AI_CLAUDE_CODE_TASKS.md` under "# Phase 27 — V2 MCP Integration". Its **entire, verbatim** text is:

```
# Phase 27 — V2 MCP Integration

Only after V1 is approved.

Potential read-only MCP tools:
ServiceNow/CMDB
AWS
Azure
VMware
Storage platforms
Backup platforms

All tools must be read-only initially.

STOP.
```

**This is a single, unnumbered prose block — unlike every other phase in the master file, which decomposes into numbered tasks (e.g. Task 27.1, 27.2, ...) with literal expected outputs.** Phase 27 has no such breakdown. This is itself a load-bearing fact, not an omission in this documentation: there is no "Task 27.1" to point to, no specific endpoint or tool function signature, and no acceptance-criteria text beyond one sentence. Any future numbered task breakdown would be **invented by whoever implements this phase**, not something already specified in the master file — and per this session's own rule ("do not invent tasks"), no such breakdown is invented here either.

Extracting exactly what the master file **does** specify:

- **Purpose** (implied, not stated in so many words): give the existing Agent/Tool pipeline read access to real external systems, as additional evidence sources alongside the existing PostgreSQL/ChromaDB data.
- **Inputs**: not specified. No request/response shape, no parameter list, no specific tool name is given anywhere.
- **Outputs**: not specified beyond "read-only."
- **Dependencies**: exactly one, explicit: **"Only after V1 is approved."**
- **Acceptance criteria**: exactly one, explicit: **"All tools must be read-only initially."** No test scenarios, no specific expected strings (contrast this with Phase 23's very specific literal expected messages).
- **External systems involved**: six named **candidates** — ServiceNow/CMDB, AWS, Azure, VMware, Storage platforms, Backup platforms — explicitly called "**Potential**" tools, i.e. a candidate list to choose from, not a mandatory checklist requiring all six to be built.

## V1 Approval Requirement — Verified Directly Against the Master File

The Phase 21–26 final evaluation (`docs/PHASE_21_TO_26_FINAL_EVALUATION.md`) states: *"Master file requires V1 'approved' first — no such approval has occurred."* Verified directly:

- **`INFRARENEW_AI_CLAUDE_CODE_TASKS.md` never formally defines "V1 approved"** as a named artifact, checklist, or project state anywhere in the file. A full-text search for "approv" finds no dedicated "V1 Approval" section.
- **The closest formal anchor is the file's own "Final Production Gate"** (a single ordered chain: Architecture → Environment → Data → Tools → Agents → Crew → Flow → API → Frontend → Unit Tests → Integration Tests → Agent Evaluation → RAG Evaluation → E2E → Security → Prompt Injection → Hallucination → Authorization → Secrets → Docker → CI/CD → Observability → Human Approval → Production), explicitly framed as what **"Production readiness requires."** It is presented once, is not repeated or renamed "V1," and is not explicitly cross-referenced from Phase 27's own text — but it is the only place the master file gives *any* concrete list resembling what "approved and stable" might require.
- **Who approves**: the master file's own "Claude Code Operating Instructions" section states this consistently, every time: *"Determine the current approved task,"* *"Stop and wait for explicit approval,"* *"If the user says 'Proceed to the next approved task,' execute exactly the next task in sequence."* Approval, throughout the entire file, is always something **the human user grants**, never something the executing AI self-certifies. Nothing in the file delegates "V1 approved" sign-off to Claude Code's own evaluation.
- **Is it a formal project state?** No. There is no `V1_APPROVED` flag, file, tag, or artifact anywhere in this repository.
- **What evidence would be required?** At minimum, the Final Production Gate's named checkpoints, each with real evidence — plus, per the operating instructions above, an explicit statement from the user that V1 is approved. Passing every gate is necessary evidence to *present* for approval; it is not itself the approval.
- **Does the current Phase 0–26 implementation satisfy the Final Production Gate?** Checked directly, gate by gate, against this project's own Phase 21–26 evaluation and Phase 26's own review:
  - **Met with real evidence**: Architecture, Environment, Data, Tools, Agents, Crew, Flow, API, Frontend, Unit Tests, Integration Tests, Agent Evaluation, Security, Prompt Injection, Hallucination, Secrets, Observability, Human Approval (the in-app approve/reject mechanism, tested).
  - **Partially met, with a disclosed gap**: RAG Evaluation (2 of 4 named metrics genuinely measured; 2 honestly reported unmeasurable without a live LLM), Authorization (real and tested, but explicitly not production-grade — self-declared role header, no real user authentication).
  - **Written but never executed for real**: Docker (Task 24.3's `docker compose up` never run — no Docker installed), CI/CD (the GitHub Actions workflow never run under real GitHub Actions — no remote configured).
  - **Not met, explicitly disclaimed by the project's own Phase 26 review**: Production — `docs/production-architecture.md` itself states the system is "not ready for real production data or real production credentials" and names 6 concrete reasons (no real authentication, no rate limiting, no ChromaDB authentication, no TLS, no database backups, no CSP).
- **What remains incomplete**: (1) an explicit statement from the user that V1 is approved — not given in this conversation; the various per-phase and multi-phase execution instructions this session received are authorizations to *do the work*, not a statement that "V1 as a whole is approved" in the sense Phase 27's own gate means. (2) The Production gate itself, which this project's own Phase 26 review found unmet. (3) Live execution confirmation of Docker and CI/CD, both currently verified only by indirect, outside-the-real-tool reproduction.

**No approval was assumed or fabricated by the review above.** It reported what was verifiable at the time. The user has since explicitly stated: *"I approve V1 and authorize implementation of Phases 27–29."* This satisfies Phase 27's one stated dependency. The other, genuine, disclosed limitations named above (no live LLM ever validated, Docker/CI execution gaps at the time) were **not** magically resolved by that statement — they bound what can honestly be claimed about this implementation, and are addressed directly in "Live-LLM Path" and "Known Limitations" below. (Docker's own execution gap has since been separately, genuinely resolved — see `docs/phases/phase-24-docker/understanding.md`'s live validation — unrelated to this phase.)

**Post-implementation update, 2026-09-20**: line 49's "self-declared role header, no real user authentication" reflects this review's own accurate historical state at the time it was written — preserved verbatim above, not rewritten. A dedicated Authentication & Authorization hardening pass (unrelated to Phase 27's own scope; commit `0a2e5f3`) has since replaced that self-declared `X-User-Role` header with a real, verified `Authorization: Bearer <token>` credential (`backend/app/security/authorization.py`) — the same endpoint this phase's MCP-backed Tool executes behind (`POST /renewals/investigate`) is now authenticated, not merely role-labeled. This does not change anything about Phase 27's own MCP-specific findings (Checklist item 9/10 in `test.md` remain accurate: no authentication handshake applies to the local stdio transport itself; the MCP tool-level allowlist/`readOnlyHint` check remains this integration's own authorization boundary) — it only updates what "real and tested, but explicitly not production-grade" endpoint-level authorization now honestly means: genuinely verified, still not per-user identity/session management (RBAC/OIDC remains V1.5).

## Sequencing: Phase 27 Only, This Round

The master file gates Phase 28 on **"Only after MCP and V1 are stable"** — not merely authorized. Since MCP did not exist before this implementation, that gate could not have been satisfied on day one regardless of the broad three-phase authorization. This implementation is Phase 27 only. "Stable" is judged, as every other phase in this project has been, by Phase 27 completing its own full Build → Test → Evaluate cycle with the complete regression suite passing and zero regressions (see `test.md`) — met. Phase 28/29 remain **not started**, pending a separate, later round.

## MCP Architecture — What Was Actually Built

Current, real, implemented architecture (`docs/architecture.md`), now extended:

```
Next.js → FastAPI → CrewAI Flow → Crew → Agents → Tools → PostgreSQL/ChromaDB
                                            └─ Capacity Agent ─┬─ CapacityTool (unchanged)
                                                                └─ ExternalStoragePlatformTool (NEW, Phase 27)
                                                                      └─ app/mcp/client.py (real MCP ClientSession)
                                                                            └─ mcp_servers/storage_platform_server.py
                                                                                  (a REAL, separate, local process)
```

Every one of the pre-existing 10 agents' Tools continued, until this phase, to operate exclusively on this project's own PostgreSQL/simulated data or its own ChromaDB knowledge base. **This is genuinely this project's first integration with any external system** — realized here via one complete, representative category (storage platforms — the user's own choice among the master file's six "potential," i.e. candidate, not mandatory, systems), since no real credentials exist anywhere in this project's history for any of the six.

**`mcp_servers/storage_platform_server.py`** — a real, standalone MCP server (the official `mcp` SDK's `FastMCP`, stdio transport), genuinely started as its own OS subprocess, exposing exactly two tools (`list_monitored_arrays`, `get_storage_utilization`), both marked `readOnlyHint=True`/`destructiveHint=False` via the MCP spec's own native `ToolAnnotations` mechanism. Backed by a small, hardcoded, **independent** dataset (never reads this project's own database) — the same "V1 uses simulated infrastructure data exclusively" principle Phase 3 already established project-wide, applied here to the first external system this project has ever spoken to.

**`app/mcp/` module** — `safety.py` (the single-source-of-truth allowlist: `ALLOWED_TOOL_NAMES`, a write-verb denylist pattern, and a live `readOnlyHint` check — three independent enforcement layers, not one), `config.py` (connection parameters for both consumption paths below), `client.py` (the deterministic client — see "Deterministic Path" below).

**`app/tools/external_storage_platform_tool.py`** — a normal `BaseTool`, the exact same shape (Pydantic `args_schema`, structured dict output, honest `evidence_available` flag) every Tool in this project has followed since Phase 5.

**Two independent consumption paths, matching this project's established "deterministic layer fully tested, live-LLM layer honestly untested" pattern (Phases 6–16):**

1. **Deterministic path (fully tested this phase, no LLM anywhere)**: `ExternalStoragePlatformTool._run()` → `app/mcp/client.py`'s `query_storage_platform()` → a real stdio `ClientSession` to the real local server → real JSON-RPC → real data back. Directly, live-verified (see `test.md`) with a captured real `initialize()`/`tools/list`/`tools/call` exchange. This is the same relationship `RAGTool.search_knowledge()` (Phase 11) has to the Knowledge/RAG Agent's untested live reasoning — a deterministic capability an Agent's tools list can carry, independently, fully verifiable without any LLM.
2. **Live-LLM path (structurally wired, honestly untested — no API key, same as every agent capability since Phase 6)**: the Capacity Agent's `tools=[CapacityTool(), ExternalStoragePlatformTool()]` — during a real `crew.kickoff()`, the LLM would decide when to call it. That call still fails with the same, real, established `ValueError("OPENAI_API_KEY is required")` this project has observed since Phase 17 — never fabricated as succeeding. `app/mcp/config.py`'s `build_storage_platform_mcp_server_config()` additionally builds CrewAI's own `MCPServerStdio`/`create_static_tool_filter` config for this same path, applying the identical allowlist — confirmed structurally correct by a direct test (`test.md`), never claimed as live-LLM-tested.

**Authorization/security, as built**: no new FastAPI endpoint — the new Tool executes only inside the existing Flow, triggered via the already-authorized `POST /renewals/investigate` (Phase 23's role gate already covers it). MCP tool responses are treated as untrusted external content: the master file's own exact Task 23.1 sentence is planted as a real field value on the real server and confirmed, live, to return as inert data with no unauthorized action resulting (direct analog of `test_prompt_injection.py`) — see `test.md`.

**Real, deterministic conflict detection**: `RiskAssessmentTool._capacity_factor()` (Phase 12, extended) now also calls the new Tool for any asset with a matching `serial_number`, and flags `external_conflict_detected=True` when the external platform's reported utilization disagrees with the internal figure by more than `EXTERNAL_UTILIZATION_CONFLICT_THRESHOLD_PERCENT` (10.0 points — a design decision, not a master-file requirement, exactly like `HIGH_UTILIZATION_THRESHOLD_PERCENT` already was). This flows into `RenewalRecommendationTool`'s existing `conflicting_evidence_detected` (now `policy_conflict OR external_conflict`) and from there into the exact, pre-existing, unmodified `app/security/evidence_messages.py` message `"Data conflict detected. Human validation required."` (Phase 23.3) — confirmed, live, end to end through a real `InfraRenewFlow.kickoff()` (see `test.md`). No new message format was invented.

**A real finding from this project's own already-installed dependencies, used directly rather than only noted**: the `crewai` package (a real V1 dependency since Phase 5/16) ships its own built-in MCP integration — `crewai.mcp.MCPServerStdio`/`MCPServerHTTP`/`MCPServerSSE`, `Agent(mcps=[...])`, and `create_static_tool_filter()` — a real, first-class, already-installed capability (the `mcp` SDK, v1.28.1, is a core, non-optional `crewai` dependency, confirmed via `pip show mcp` → `Required-by: crewai`). This implementation uses it directly for the live-LLM path's config (`app/mcp/config.py`) rather than building a parallel mechanism.

## MCP vs. Existing CrewAI Tools — the Architectural Difference

| | Existing internal Tool | MCP-backed Tool |
|---|---|---|
| **Pattern** | `Agent → CrewAI BaseTool (in-process Python) → SQLAlchemy Session / ChromaDB collection` | `Agent → CrewAI Tool adapter → MCP Client → [transport] → MCP Server (a separate process) → external system` |
| **Trust boundary** | Operates on data this project fully owns, controls, and validates (simulated/seeded per Phase 3) | Crosses into a system and code this project does **not** own or control — a new, unaudited execution surface |
| **Process/network boundary** | In-process Python function call; no network hop | A real process boundary, typically also a real network hop (latency, availability, transport security all become real concerns for the first time) |
| **Schema** | Fixed, authored, and reviewed at development time (Pydantic `args_schema`) | **Discovered at runtime** from whatever the server advertises — not authored by this project, and could change without this project's knowledge |
| **Authentication** | Implicitly trusts the already-authenticated request context (Phase 23's role gate on the 2 write endpoints; reads are open) | Needs its **own**, separate, per-external-system credential (a ServiceNow token, an AWS key, etc.) — new secrets-management surface `app/config.py`/`.env.example` would need to grow to cover |

**This project's own build confirms the reading**: exactly as analyzed, `ExternalStoragePlatformTool` consumes an external MCP server — no code anywhere exposes this project's own Tools/data outward via an MCP server for some other consumer.

## Consistency With Existing Architecture Documentation

No conflict between this implementation and `docs/architecture.md`, `docs/security-architecture.md` (its authorization boundary and "only after V1 is approved and stable" gate are both honored exactly as designed), and `docs/human-in-the-loop.md` (the new capability adds only analysis/cross-check evidence, never a new path to an executed action). `docs/agents.md`'s Capacity Agent row has been updated to reflect the new tool.

One pre-existing document, `docs/security-architecture.md`, remains stale (unrelated to this phase — its own "Status" line still reads "Documentation only... No authentication... is implemented" even though Phase 23 implemented real authorization) — noted, not corrected, since it is outside this phase's own scope.

## Scope

Implemented: the real MCP server, the real deterministic client, the new Tool, the Capacity Agent extension, the real conflict-detection wiring, all tests, and this documentation. Not implemented: any other of the five remaining "potential" categories (ServiceNow/CMDB, AWS, Azure, VMware, backup platforms) — genuinely no credentials exist for any of them, and the master file names them as candidates, not a mandatory checklist. Phase 28 (A2A) and Phase 29 (Predictive Renewal Intelligence) — explicitly not started, per "Sequencing" above.

## Out of Scope

Any change to `INFRARENEW_AI_CLAUDE_CODE_TASKS.md`. Any of the other five "potential" MCP categories. Phase 28/29.

## Dependencies

Phase 26 (Production Readiness) — commit `5c486a1` — and all phases before it. The user's explicit "I approve V1 and authorize implementation of Phases 27–29" statement, which satisfies Phase 27's one stated master-file dependency.

## Hardening Pass — 2026-09-20 (Phases 27–29 Execution Round)

Before this phase's single commit, the existing WIP above was inspected against a more detailed checklist (input/output validation, timeout, retry/backoff, authentication/TLS configuration, secret redaction, audit logging, malicious/malformed content handling, deterministic normalization — the same categories a real external read-only MCP integration should be judged against) and four genuine gaps were found and fixed. No architecture change; no new external category; no new endpoint.

1. **Denylist verb coverage.** `app/mcp/safety.py`'s write-verb denylist covered `create/update/delete/remove/write/set/purchase/renew/approve/reject/send/execute/modify/patch/put/post` but not `start/stop/restart/remediate/provision/deploy/terminate/rotate` — all real infrastructure-mutating verbs a genuine ServiceNow/AWS/Azure/VMware/backup-platform tool could plausibly expose. Added; all 13 verb families now independently tested.
2. **A malformed/unexpected-shape MCP response crashed instead of failing closed.** `ExternalStoragePlatformTool._run()` called `.get()` directly on whatever `query_storage_platform()` returned as `result`, assuming it was always a dict. Confirmed live: a response shaped as a bare string raised an uncaught `AttributeError` — a real violation of this project's "never crash, always report `evidence_available: False`" principle (every Tool since Phase 5). Fixed with an `isinstance(record, dict)` guard; verified with a dedicated test.
3. **No retry/backoff existed for transient MCP transport failures**, and a returned `error` string was redacted only if a caller happened to log it (Task 21.1's redaction applies to `log_event()`, not to a value simply returned). Added a bounded retry (`MCP_MAX_ATTEMPTS = 3`, linear backoff `MCP_RETRY_BACKOFF_SECONDS = 0.2`) that retries only genuinely transient failures — confirmed live that `asyncio.wait_for`'s timeout, inside `stdio_client`/`ClientSession`'s own anyio task group, arrives wrapped in an `ExceptionGroup` around a real `anyio.BrokenResourceError`, never as a bare `TimeoutError` (`_is_retryable()` recurses into `.exceptions` to classify it correctly) — and never retries a `DisallowedToolError` or a deterministic tool-level failure (retrying either would either bypass policy or waste time for an unchanged outcome). `redact_message()` is now applied to the `error` string before it is *returned*, not only when it is later logged, since a caller (an Agent's evidence output, a future API response) could otherwise surface an unredacted secret-shaped value that was never itself logged.
4. **A real Docker build defect**, found by actually building the backend image (`docker build`, not static inspection): `backend/Dockerfile` only ever `COPY`s `app/`, never the new, sibling `mcp_servers/` directory `app/mcp/config.py` depends on at runtime — confirmed live, inside the built (pre-fix) container, that the server script does not exist (`os.path.exists(...)` → `False`) and a real MCP call genuinely fails closed as a result. A first fix (`COPY mcp_servers ./mcp_servers` placed before `pip install .`) produced a *second*, different real build failure — setuptools' flat-layout auto-discovery refuses a directory with two top-level packages present (`error: Multiple top-level packages discovered in a flat-layout: ['app', 'mcp_servers']`). Corrected by moving the new `COPY` line to *after* `pip install .` (mirroring the Dockerfile's own pre-existing comment about `app/` needing to be present before install, extended here to the same constraint for a second top-level directory). Re-built and re-verified live: the server script exists in the container and a real `query_storage_platform()` call inside it returns real data.

**Authentication / TLS — explicitly not applicable, not fabricated.** The one real, representative MCP server this phase connects to is a local stdio subprocess (a real OS process, real JSON-RPC over a real pipe) — there is no network hop and therefore no authentication handshake or TLS negotiation to configure for it, exactly as `plan.md`'s risk table already stated ("N/A for a local stdio subprocess"). A real ServiceNow/AWS/Azure/VMware/backup-platform category would need both, over a real network transport (`MCPServerHTTP`/`MCPServerSSE`), and neither exists here because no real credentials or endpoints exist for any of the master file's five other "potential" categories — building a fake TLS/auth layer around a local pipe that has no network boundary would be fabricating a control this phase's actual architecture has no use for, not implementing one. This is recorded as a disclosed limitation, not silently omitted.

**Authorization** (as distinct from the transport-level authentication above): enforced entirely by the tool-level policy layer this phase already built and tested — `assert_tool_is_allowed()`'s allowlist + denylist + live `readOnlyHint` check. A tool name outside `ALLOWED_TOOL_NAMES`, or one a live server declares `readOnlyHint=False` for, is rejected regardless of what the connected server otherwise claims — this *is* this integration's authorization boundary, and it is directly, repeatedly tested (see `test.md`).

**External MCP server execution.** `git remote -v` (checked as part of this same execution round's Phase 25 re-check) confirms no GitHub remote is configured, and no real external MCP server credentials exist for any of the master file's six "potential" categories, for either category — so, per this project's own established honesty rule: **external MCP server execution not validated; local MCP server validation completed.** That is the accurate, complete state of this phase's external-system validation — not a gap silently left unstated.

## Future Considerations

If a future phase adds a real LLM API key, the live-LLM path (the Capacity Agent's live use of `ExternalStoragePlatformTool` during a real `crew.kickoff()`) becomes meaningfully testable for the first time — currently it is structurally correct but genuinely unverified, exactly like every other agent capability since Phase 6. If real credentials for any of the other five "potential" categories ever become available, the same architecture (a real, standalone MCP server or a real third-party one, `app/mcp/safety.py`'s allowlist pattern, the deterministic-client-plus-live-LLM-path split) generalizes directly — no redesign needed, only a new server config and a new Tool. Phase 28 (A2A) planning should begin only once this phase has been used and remains stable, per the master file's own gate.
