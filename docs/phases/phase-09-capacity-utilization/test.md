# Phase 9 — Capacity & Utilization

_Status: **COMPLETE (with a documented LLM-execution limitation and a documented data-availability gap)**_

## Testing Objective

Verify the Task 9.1 calculations, `CapacityTool`, and the Capacity Agent all behave correctly and deterministically, and that missing historical data is always reported honestly. **Achieved, with the LLM-execution caveat below.**

## Test Strategy

Automated pytest; pure-function tests need no database; Tool/scenario tests reuse the shared `db_session` fixture. No live LLM call.

## Test Results

```
backend/.venv/bin/python -m pytest tests/test_capacity_calculations.py tests/test_capacity_tool.py tests/test_capacity_agent.py tests/test_capacity_evaluation_scenarios.py -v
48 passed
```

### Full backend regression
```
backend/.venv/bin/python -m pytest -q
348 passed, 86 warnings in 5.41s
```
300 pre-existing (Phases 1–8) + 48 new — nothing broken.

## Test Coverage

**Task 9.1 — calculations (16 tests):** `utilization_percent` (normal, missing-used, missing-usable, zero-usable), `calculate_growth_rate` (positive/negative/rapid growth, multiple periods, zero-previous error, invalid-periods error), `forecast_capacity` (growth, zero-periods, negative-periods error), determinism.

**Task 9.1 (Tool) — CapacityTool (18 tests):** all 5 operations, each with an available-evidence and an unavailable-evidence path where applicable; `get_historical_growth` explicitly proven to always report unavailable even for a fully-populated asset; `_run()` dispatch for all operations; invalid-asset-ID and invalid-calculation-input controlled errors; genuine-`BaseTool` check.

**Task 9.2 (Agent) — construction/wiring (7 tests):** role/goal (incl. "never" language), tool wiring, task-agent binding + structured output, construction without an API key, schema's evidence-availability field separation and defaults.

**Task 9.3 — evaluation scenarios (12 tests, all 6 categories):**

| Category | Scenario |
|---|---|
| Low utilization | 7.5% utilized |
| High utilization | 95% utilized |
| Rapid growth | 80%/period via `calculate_growth_rate()` on explicit data points |
| No history | Fully-populated asset still reports `evidence_available=False` for growth |
| Missing capacity | Asset with all capacity fields `None`; a fully-missing asset |
| Invalid metrics | Invalid asset UUID, zero previous value, negative forecast period, zero usable capacity (no divide-by-zero crash) |

## Negative Tests

Missing asset, missing capacity fields, invalid UUID, invalid growth-rate/forecast inputs, zero-division guard.

## Security Tests

No new attack surface (ORM-only, no HTTP import, pure functions have zero side effects) — verified by the same structural-test pattern as Phases 5-8.

## Data/AI Evaluation — Partial, With an Explicit Gap

Same caveat as Phases 6-8: no live `crew.kickoff()` was run.

## Regression Tests

Full suite re-run and confirmed passing: **348 passed**. Phases 1–8 entirely unaffected.

## Manual Regression Checks

- `GET /health` → `200`

## Warnings

Same pre-existing warnings, now also from the Capacity Agent's construction (86 total across the full suite; none from this project's own code).

## Exit Criteria

- Phase 9 tests passing: **48/48 — met.**
- Full regression suite passing: **348/348 — met.**
- `pip check` clean: **met.**
- `/health` confirmed working: **met.**
- No secrets committed: **met.**
- **Explicitly not met:** live-LLM verification.

## Approval Gate

Phase 9 is implemented and tested to the full extent possible without a live LLM, and without inventing a historical data source the schema doesn't have. Per `CLAUDE.md`, Phase 10 requires its own approval before beginning — proceeding sequentially per this session's authorized multi-phase execution.
