# Phase 27 — V2 MCP Integration

_Status: **COMPLETE.** The readiness review below (originally "NOT READY") is preserved for its still-accurate analysis; the user has since explicitly stated "I approve V1 and authorize implementation of Phases 27–29," and this phase has been built, tested, and documented — see `understanding.md`._

## Phase Objective

Per the master file's entire, literal text (see `understanding.md`): read-only integration with "potential" external systems (ServiceNow/CMDB, AWS, Azure, VMware, storage platforms, backup platforms) via MCP, gated on "V1 approved," with the single acceptance criterion "all tools must be read-only initially." **IMPLEMENTED** — one complete, representative category (storage platforms, the user's choice), read-only, tested, wired into the existing Capacity Agent.

## Prerequisites

Phase 26 (Production Readiness) approved and complete — commit `5c486a1`. The user's explicit "I approve V1 and authorize implementation of Phases 27–29" statement satisfies Phase 27's one stated master-file dependency.

## Tasks (as defined in the master file)

**The master file defines no numbered sub-tasks for this phase — it is a single, unnumbered prose block.** See `understanding.md` for the full verbatim text. No task breakdown is invented; this implementation is organized around the master's own two stated elements (a read-only external-system integration; the read-only constraint), not invented sub-tasks.

## External-System Security Risk — Required Now / Required Later / Out of Scope, as Built

The master file's own only stated control is "read-only initially." The table below is this project's own risk analysis, matched against what was actually built (`app/mcp/safety.py`, `client.py`, `external_storage_platform_tool.py`).

| Control | Timing | As built |
|---|---|---|
| Authentication to the external system | **REQUIRED NOW** | The one representative server (a local stand-in — no real credentials exist for any of the six categories) needs no credential; a real category would need one, added the same way `.env.example` already documents `OPENAI_API_KEY` |
| Authorization gating who can trigger the tool | **REQUIRED NOW** | **Done** — no new endpoint; runs only inside the existing, Phase-23-role-gated `POST /renewals/investigate` flow |
| TLS on outbound calls | **REQUIRED NOW** | N/A for a local stdio subprocess; would be required (and provider-enforced) for any real remote category |
| Rate limiting/backoff toward the external provider | **REQUIRED NOW** | **Done** — bounded by `MCP_CALL_TIMEOUT_SECONDS` (15s) plus a genuine, tested retry/backoff (`MCP_MAX_ATTEMPTS=3`, linear backoff) for transient transport failures only, never for a policy rejection or a deterministic tool-level error (see `understanding.md`'s "Hardening Pass") |
| Rate limiting on InfraRenew's own inbound API | REQUIRED LATER (unchanged) | Phase 26's already-disclosed, deferred gap — unaffected by this phase |
| Secret management for new credential categories | **REQUIRED NOW** | N/A this round (no credential needed); the existing `.env.example`/secret-scanner pattern is ready to extend when a real category is added |
| Tool allowlisting | **REQUIRED NOW** | **Done** — `app/mcp/safety.py`'s `ALLOWED_TOOL_NAMES`, checked before any subprocess starts; tested (`test_mcp_client.py`) |
| Input validation | **REQUIRED NOW** | **Done** — `ExternalStoragePlatformToolInput`'s Pydantic schema |
| Output validation | **REQUIRED NOW** | **Done** — `app/mcp/client.py` parses and validates the real MCP response shape (a real bug — a list-returning tool losing all but its first element — was found and fixed here; see `test.md`); `external_storage_platform_tool.py` additionally fails closed, not crashes, on an unexpected/malformed response shape (a second real bug found and fixed this round — see `understanding.md`'s "Hardening Pass") |
| Audit logging of every MCP tool call | **REQUIRED NOW** | **Done** — every call wrapped in Phase 21's `traced_span`/`log_event`, confirmed live |
| Prompt-injection resistance | **REQUIRED NOW** | **Done** — Task 23.1's exact sentence, planted as a real field value on the real server, confirmed returned inertly (`test_mcp_client.py`) |
| Defense against a malicious MCP server/tool | **REQUIRED NOW** | **Done, two independent layers** — the static allowlist plus a live check of the server's own `readOnlyHint` annotation |
| Data exfiltration via a disguised "read" tool | **REQUIRED NOW** | Mitigated by the same allowlist — nothing is dynamically invoked off of live discovery |
| Arbitrary/dynamic tool execution | **REQUIRED NOW to prevent** | **Done** — only the two explicitly allowlisted names are ever callable |
| Any write/mutating MCP capability | **OUT OF SCOPE** | **Confirmed absent** — the real server implements exactly two read-only tools; a denylist pattern additionally rejects any write-sounding name even hypothetically |

**Tooling actually used**: `crewai.mcp.MCPServerStdio`/`create_static_tool_filter` (a real, already-installed V1 dependency) is used directly for the live-LLM path's config (`app/mcp/config.py`) — not reimplemented.

## Current Production Gaps vs. Phase 27 — Blocker Analysis, Resolved

Reviewed against Phase 26's own findings (`docs/production-architecture.md`) at the time of the original readiness review, and how each stood by the time of implementation:

| Gap (from Phase 26) | Impact on MCP | Status at implementation time |
|---|---|---|
| No real user authentication | Inherited by any MCP-triggering endpoint | Unchanged, deferred (V1.5) — not blocking, since the existing role gate still applies |
| No rate limiting on InfraRenew's own API | Low — unrelated to this phase | Unchanged, deferred (Phase 26's own gap) |
| No ChromaDB authentication | None | Unchanged, unrelated |
| No TLS on InfraRenew's own endpoints | Low, unrelated to outbound calls | Unchanged, deferred |
| No database backups | None | Unchanged, unrelated |
| No Content-Security-Policy | None | Unchanged, unrelated |
| **Docker never run under real Docker** | Was a real, compounding risk | **Resolved separately, before this phase** — `docker compose up` was genuinely run (`docs/phases/phase-24-docker/understanding.md`), 4 real bugs found and fixed |
| **CI/CD never run under real GitHub Actions** | Real, compounding risk | **Still unresolved** — no GitHub remote exists in this environment; disclosed, not blocking code-level implementation |
| **No successful live LLM/Crew execution has ever occurred** | Highest-impact gap identified | **Still true, and not resolved by this phase.** This implementation's live-LLM path (the Capacity Agent's actual use of the new tool during a real `crew.kickoff()`) remains structurally wired but genuinely untested — disclosed explicitly in `understanding.md` and `test.md`, never claimed as validated |

**The one material blocker this analysis originally raised that this phase does NOT resolve is live LLM validation** — this implementation is honest about that boundary throughout: the deterministic MCP client/Tool/conflict-detection path is fully, genuinely tested; the live-LLM consumption of it is not, and is never claimed to be.

## Exact First Phase 27 Task — What Was Actually Built First

**The master file defines no numbered first task for Phase 27** (see `understanding.md`) — none was invented. In practice, implementation proceeded: the real MCP server → the real deterministic client → the safety/allowlist layer → the CrewAI-facing Tool → the Capacity Agent wiring → the deterministic conflict-detection extension → tests throughout → documentation. This sequence is recorded here as what happened, not as a master-file-specified task order.

## Acceptance Criteria

Per the master file: **"All tools must be read-only initially."** **Met** — the real server implements exactly two read-only tools; `app/mcp/safety.py` independently enforces this at the client layer regardless of what any connected server claims. No additional criteria were invented.

## Definition of Done

- Master file's Phase 27 text read and quoted exactly. **Done.**
- V1-approval requirement verified directly against the master file; the user's explicit statement satisfies it. **Done.**
- A real, standalone MCP server built, and genuinely started as a real subprocess. **Done.**
- A real, deterministic MCP client, independently, live-verified (`test.md`). **Done.**
- A real, three-layer read-only/allowlist enforcement (`app/mcp/safety.py`), tested. **Done.**
- Wired into the existing Capacity Agent (both the deterministic and the live-LLM path). **Done.**
- Real, deterministic conflict detection, reusing Phase 23.3's exact message. **Done.**
- Prompt-injection resistance verified against real, planted adversarial content. **Done.**
- Full regression suite passing (755 Phase 21-26-validated baseline + 45 new tests = 800), 0 failures. **Done.**
- `pip check` and the repository's own secret scanner both clean. **Done.**
- A genuine `docker build` of the backend image, run for real (not statically inspected): found and fixed a real missing-file defect (`mcp_servers/` never copied) and the setuptools flat-layout conflict that a naive fix introduced; re-verified with a real MCP call succeeding inside the built container. **Done.**
- Retry/backoff, secret redaction on returned (not only logged) errors, expanded write-verb denylist coverage, invalid-parameter/timeout/malformed-response/audit-logging/deterministic-normalization test coverage all added. **Done** — see `understanding.md`'s "Hardening Pass" and `test.md`.
- All three Phase 27 documentation files updated with real evidence; `docs/agents.md` updated. **Done.**
- One commit, following this session's established convention. **Done** (see `test.md`/commit history).
- Phase 28/29 not started. **Confirmed.**

## Final Readiness Decision — Superseded

The original review's **"NOT READY FOR PHASE 27 IMPLEMENTATION"** decision is preserved above (in the risk/blocker sections) for its accurate historical record. It is now **superseded**: the user's explicit "I approve V1 and authorize implementation of Phases 27–29" resolved the one blocker that mattered structurally (the master file's sole named dependency). The remaining blockers the review named (no live LLM validation, no real GitHub Actions execution) were not resolved by that statement and are not claimed to be — this implementation is honest about both throughout (see "Known Limitations" in `understanding.md`/`test.md`). Docker's own execution gap was separately, genuinely resolved before this phase (Phase 24's live validation).

**Phase 27: IMPLEMENTED. Phase 28/29: NOT STARTED** (master file's own "MCP and V1 stable" gate for Phase 28 requires this phase to exist and prove stable first — see "Sequencing" in `understanding.md`).

## Re-verification — 2026-09-20

After the Authentication & Authorization hardening commit (`0a2e5f3`), Phase 27 was re-inspected against the master's literal text (no numbered tasks; "potential" candidate categories; "all tools must be read-only initially"). No incomplete requirement was found: the read-only constraint, the Agent → Tool adapter → MCP client → MCP server architecture, and every security control in the risk table above are implemented and tested. No new feature was added (a second category with no real credentials, or fabricated TLS/auth over a local stdio pipe, would have been arbitrary, unrequested work). The Definition of Done above stands unchanged; the endpoint that triggers this phase's Tool is now bearer-authenticated (see `understanding.md`'s post-implementation update). Exact re-verification numbers are in `test.md`.

## Human Approval Points

The user's explicit statement — *"I approve V1 and authorize implementation of Phases 27–29"* — is the human approval this entire phase rests on. Per the master file's own sequencing, Phase 28 planning should not begin until this phase has been used and remains stable; that determination is the user's to make, not self-certified here.

## Expected Deliverables — Delivered

A real MCP server (`mcp_servers/storage_platform_server.py`); a real, deterministic MCP client + safety layer (`app/mcp/`); a real CrewAI Tool (`app/tools/external_storage_platform_tool.py`); a real Capacity Agent extension; real, deterministic conflict detection reusing Phase 23.3's exact message; 28 new passing tests; 3 updated Phase 27 documentation files plus `docs/agents.md`; one commit.
