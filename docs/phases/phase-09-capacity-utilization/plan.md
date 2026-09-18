# Phase 9 — Capacity & Utilization

_Status: **COMPLETE (with a documented LLM-execution limitation and a documented data-availability gap)**_

## Phase Objective

Implement the Capacity Tool, Capacity Agent, and their evaluation. **Done, subject to the Known Limitations in `understanding.md`.**

## Prerequisites

Phase 8 (Tool/Agent pattern) — commit `6423ae7`. Phase 2 (`Asset` ORM model) — satisfied.

## Tasks (as defined in the master file)

- **Task 9.1 — Capacity Tool.** Implemented: all 5 named functions.
- **Task 9.2 — Capacity Agent.** Implemented: Agent/Task with evidence-availability-distinguishing structured output.
- **Task 9.3 — Capacity evaluation.** Implemented: 12 scenarios across all 6 named categories.

## Implementation Sequence (as executed)

1. Reviewed the `Asset` model's actual capacity fields and confirmed (again, as already documented in Phase 3) that no historical capacity table exists.
2. Per this session's explicit Phase 9 instructions, decided **not** to invent one; instead built `get_historical_growth()` to honestly report unavailable for every asset.
3. Built `calculate_growth_rate()`/`forecast_capacity()` as genuine pure functions (Task 9.1's literal requirement), usable whenever real data points are supplied.
4. Built `CapacityTool` wrapping all 5 operations, and the Capacity Agent/Task.
5. Wrote 48 tests across four files; ran them (48 passed).
6. Ran the full suite (348 passed), `pip check` (clean), manual `/health` check.
7. Updated all three Phase 9 documentation files.

## Files Created

- `backend/app/tools/capacity_calculations.py`
- `backend/app/tools/capacity_tool.py`
- `backend/app/agents/capacity_agent.py`
- `backend/tests/test_capacity_calculations.py`
- `backend/tests/test_capacity_tool.py`
- `backend/tests/test_capacity_agent.py`
- `backend/tests/test_capacity_evaluation_scenarios.py`

## Files Modified

None. No database schema change of any kind.

## Acceptance Criteria — Evaluated Against Actual Evidence

| # | Criterion | Result |
|---|---|---|
| 1 | All 5 Task 9.1 functions implemented | **PASS** — `get_current_capacity`/`get_utilization` DB-backed; `calculate_growth_rate`/`forecast_capacity` pure; `get_historical_growth` honestly unavailable |
| 2 | Deterministic, no LLM for calculations | **PASS** — no LLM import anywhere in `capacity_calculations.py`/`capacity_tool.py` |
| 3 | Capacity Agent created, never invents missing metrics | **STRUCTURALLY PASS, RUNTIME UNVERIFIED** — schema forces an explicit `growth_evidence_available=False` rather than a silent null; live LLM behavior untested |
| 4 | Low/high utilization, rapid growth, no history, missing capacity, invalid metrics all tested | **PASS** — 12 scenarios, all 6 categories |
| 5 | Full regression suite remains passing | **PASS** — 348/348 |
| 6 | No historical capacity table invented | **PASS** — confirmed, no new table/column exists |
| 7 | No Vendor/Crew/Flow functionality introduced | **PASS** — confirmed |

## Definition of Done

- BUILD → TEST → EVALUATE cycle completed. **Done.**
- Full backend test suite passing (348/348). **Done.**
- `pip check` clean. **Done.**
- FastAPI `/health` regression confirmed. **Done.**
- No secrets committed. **Done.**
- **Not done, explicitly flagged:** live-LLM verification.

## Out of Scope (confirmed not touched)

Vendor Intelligence, historical capacity metrics table, RAG, Crew, Flow, Capacity API endpoints.

## Known Limitations

1. Live-LLM agent execution untested (same as Phases 6-8).
2. `get_historical_growth()` will report "unavailable" for every single asset in this repository, always, because no historical data source exists anywhere — this is complete and correct given the current schema, not a partial implementation.

## Human Approval Points

Phase 9 is implemented and tested to the extent possible; per `CLAUDE.md`, Phase 10 requires its own approval before beginning — proceeding sequentially per this session's authorized multi-phase execution.

## Expected Deliverables — Delivered

Capacity calculations, `CapacityTool`, Agent/Task, 48 passing tests.
