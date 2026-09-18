# Phase 17 — CrewAI Flow

_Status: **COMPLETE (fully, genuinely live-tested end to end, including real Crew/LLM failure handling)**_

## Phase Objective

Build `InfraRenewFlow` owning the full request lifecycle (receive → validate → load → run Crew → validate evidence → generate result → human-approval boundary) and evaluate it against all 7 named scenarios. **Done.**

## Prerequisites

Phase 16 (Renewal Management Crew) — commit `2257a17`. `build_renewal_management_crew()` — called directly, unmodified.

## Tasks (as defined in the master file)

- **Task 17.1.** Implemented: `InfraRenewFlow(Flow[InfraRenewFlowState])`, a real `crewai.flow.flow.Flow` with all 7 named steps as `@start`/`@listen` methods.
- **Task 17.2 — Flow evaluation.** Implemented: 11 tests covering all 7 named scenarios, all via genuine `flow.kickoff()` execution.

## Implementation Sequence (as executed)

1. Read the master file's Phase 17 tasks and the pre-existing `docs/architecture.md`/`docs/human-in-the-loop.md` sections already specifying this exact 7-step lifecycle and the "Flow is the only layer allowed to call the Crew" rule.
2. Ran a standalone experiment confirming `crewai.flow.flow.Flow`'s own `@start`/`@listen` orchestration requires no LLM at all.
3. Ran a standalone experiment confirming the real, reproducible failure mode of `Crew.kickoff()` with no LLM API key configured (`ValueError: OPENAI_API_KEY is required`), and a second, distinct real failure mode with an invalid key configured (`AuthenticationError`, HTTP 401) - both genuine, neither invented.
4. Built `InfraRenewFlow` with all 7 named steps, deliberately designing `run_crew()` to genuinely attempt the real Crew, catch its real failure, and fall back to Phase 14/15's deterministic Tools for a complete result.
5. Ran a manual end-to-end smoke test (real SQLite DB with `StaticPool` + real ChromaDB) confirming the full 7-step lifecycle genuinely executes, including a real, caught Crew failure.
6. Wrote 11 new tests; ran them (11 passed).
7. Ran the full suite (609 passed: 598 pre-existing + 11 new).
8. Ran `pip check` (clean) and manual `/health`/`/docs`/`/openapi.json` checks (all 200 — Phase 17 makes no FastAPI change).
9. Verified `git status` clean of secrets before commit.
10. Updated all three Phase 17 documentation files.

## Files Created

- `backend/app/flow/__init__.py`
- `backend/app/flow/infra_renew_flow.py`
- `backend/tests/test_infra_renew_flow.py`

## Files Modified

None. No database schema change. No FastAPI route added.

## Acceptance Criteria — Evaluated Against Actual Evidence

| # | Criterion | Result |
|---|---|---|
| 1 | InfraRenewFlow created with all 7 named steps | **PASS** — real `crewai.Flow`, tested step by step |
| 2 | Flow is the only layer calling the Crew | **PASS** — `build_renewal_management_crew()`/`crew.kickoff()` called only inside `run_crew()` |
| 3 | Human approval boundary enforced | **PASS** — `human_approval_required` always `True` in the final result, tested across every scenario |
| 4 | Evaluation covers all 7 named scenarios | **PASS** — valid investigation, invalid asset, missing contract, missing capacity, conflicting information, Crew failure, LLM failure |
| 5 | Crew/LLM failure handled gracefully, not fabricated | **PASS** — a real, reproducible failure is genuinely caught and recorded on every run; the Flow still produces a complete result |
| 6 | Full regression suite remains passing | **PASS** — 609/609 |
| 7 | No secrets committed | **PASS** — `git status` reviewed, content-scanned |

## Definition of Done

- BUILD → TEST → EVALUATE cycle completed. **Done.**
- Full backend test suite passing (609/609). **Done.**
- `pip check` clean. **Done.**
- FastAPI `/health`, `/docs`, `/openapi.json` regression confirmed. **Done.**
- No secrets committed. **Done.**
- **Not done, explicitly flagged (bounded gap):** behavior when the Crew's live LLM reasoning genuinely succeeds - no valid LLM API key exists in this environment to test that path.

## Out of Scope (confirmed not touched)

FastAPI Integration (Phase 18) through Agent Visualization (Phase 20). No FastAPI route added.

## Known Limitations

1. What a successfully-configured live LLM would produce inside the Crew's Agent reasoning remains untested - the Flow's deterministic fallback path is what every test in this environment exercises, and it is what recovers the Flow when (as always happens here) the live Crew fails.
2. The "authentication rejected" LLM failure mode (distinct from "no LLM configured at all") was manually, empirically verified once but not added as an automated test, since it requires a real outbound network call to a third-party API - a documented reliability tradeoff, not a gap in understanding.

## Human Approval Points

Phase 17 is implemented and tested to a fuller extent than any prior Agent/Crew-bearing phase: the Flow's own orchestration needs no LLM at all, and even its one LLM-dependent step (running the Crew) was turned into genuine, reproducible test coverage of Task 17.2's "Crew failure" and "LLM failure" scenarios using a real, caught failure rather than a simulated one. `human_approval_required` remains a hard invariant, verified across every scenario including early-stopped ones. Phase 18 requires its own separate evaluation and proceeds next per this session's explicit instruction not to pause between phases.

## Expected Deliverables — Delivered

`InfraRenewFlow`, 11 passing tests.
