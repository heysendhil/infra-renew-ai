# Phase 8 — Renewal Monitoring Agent

_Status: **COMPLETE (with a documented LLM-execution limitation)**_

## Phase Objective

Implement the renewal timing calculations and the Renewal Monitoring Agent. **Done, subject to the Known Limitation in `understanding.md`.**

## Prerequisites

Phase 7 (Tool/Agent pattern) — commit `60f8d3c`. Phase 2 (`Contract` ORM model) — satisfied.

## Tasks (as defined in the master file)

- **Task 8.1.** Implemented: `days_to_expiry()`, `compute_notice_deadline()`, `renewal_window()`.
- **Task 8.2.** Implemented: `RenewalMonitoringTool` + Renewal Monitoring Agent/Task with configurable risk windows.

## Implementation Sequence (as executed)

1. Built the three pure date-math functions (Task 8.1) first, resolving the day-30 boundary ambiguity and the "expired" bucket as explicit design decisions.
2. Built `RenewalMonitoringTool` wrapping them with real `Contract` data access, exposing configurable boundary parameters (Task 8.2's "configurable risk windows").
3. Built the Renewal Monitoring Agent/Task.
4. Wrote 42 tests across four files; ran them (42 passed).
5. Ran the full suite (300 passed), `pip check` (clean), manual `/health` check.
6. Updated all three Phase 8 documentation files.

## Files Created

- `backend/app/tools/renewal_calculations.py`
- `backend/app/tools/renewal_monitoring_tool.py`
- `backend/app/agents/renewal_monitoring_agent.py`
- `backend/tests/test_renewal_calculations.py`
- `backend/tests/test_renewal_monitoring_tool.py`
- `backend/tests/test_renewal_monitoring_agent.py`
- `backend/tests/test_renewal_monitoring_evaluation_scenarios.py`

## Files Modified

None.

## Acceptance Criteria — Evaluated Against Actual Evidence

| # | Criterion | Result |
|---|---|---|
| 1 | `days_to_expiry`, `notice_deadline`, `renewal_window` implemented deterministically | **PASS** — 13 pure-function tests |
| 2 | Renewal Monitoring Agent created | **PASS** — role/goal/tool-wiring verified |
| 3 | Configurable risk windows | **PASS** — `boundaries` parameter + Tool input fields, tested with non-default boundaries |
| 4 | Normal/upcoming/due/expired/negative/deterministic scenarios tested | **PASS** — 10 scenarios in the dedicated evaluation file |
| 5 | Full regression suite remains passing | **PASS** — 300/300 |
| 6 | No Capacity/Vendor/Crew/Flow functionality introduced | **PASS** — confirmed |

## Definition of Done

- BUILD → TEST → EVALUATE cycle completed. **Done.**
- Full backend test suite passing (300/300). **Done.**
- `pip check` clean. **Done.**
- FastAPI `/health` regression confirmed. **Done.**
- No secrets committed. **Done.**
- **Not done, explicitly flagged:** live-LLM verification.

## Out of Scope (confirmed not touched)

Capacity & Utilization, Vendor Intelligence, RAG, Crew, Flow, Renewal API endpoints, `Renewal` ORM model changes.

## Known Limitations

Same live-LLM limitation as Phases 6-7 (see `understanding.md`). This phase computes from `Contract.end_date` only, not from existing `Renewal.renewal_due_date` records — a deliberate scope choice, not an oversight (see `understanding.md`'s Future Considerations).

## Human Approval Points

Phase 8 is implemented and tested to the extent possible; per `CLAUDE.md`, Phase 9 requires its own approval before beginning — proceeding sequentially per this session's authorized multi-phase execution.

## Expected Deliverables — Delivered

Calculation functions, `RenewalMonitoringTool`, Agent/Task, 42 passing tests.
