# Phase 8 — Renewal Monitoring Agent

_Status: **COMPLETE (with a documented LLM-execution limitation)**_

## Testing Objective

Verify the Task 8.1 calculations, `RenewalMonitoringTool`, and the Renewal Monitoring Agent all behave correctly and deterministically. **Achieved, with the LLM-execution caveat below.**

## Test Strategy

Automated pytest; pure-function tests need no database at all; Tool/scenario tests reuse the shared `db_session` fixture. No live LLM call anywhere.

## Test Results

```
backend/.venv/bin/python -m pytest tests/test_renewal_calculations.py tests/test_renewal_monitoring_tool.py tests/test_renewal_monitoring_agent.py tests/test_renewal_monitoring_evaluation_scenarios.py -v
42 passed
```

### Full backend regression
```
backend/.venv/bin/python -m pytest -q
300 passed, 71 warnings in 5.05s
```
258 pre-existing (Phases 1–7) + 42 new — nothing broken.

## Test Coverage

**Task 8.1 — calculations (13 tests):** `days_to_expiry` (future/past/same-day), `compute_notice_deadline`, `renewal_window` for all 4 named buckets plus the day-30 boundary and the `"expired"` bucket, configurable boundaries, determinism.

**Task 8.2 (Tool) — RenewalMonitoringTool (14 tests):** all 3 operations against real `Contract` data (computed value + missing-evidence path each), missing-contract handling across all operations, default-to-today vs. explicit-reference-date behavior, configurable boundaries via `_run()`, invalid-ID controlled error, genuine-`BaseTool` check.

**Task 8.2 (Agent) — construction/wiring (7 tests):** role/goal (incl. "configurable" language), tool wiring, task-agent binding + structured output, construction without an API key, schema shape/defaults.

**Evaluation scenarios (10 tests, per this session's explicit Phase 8 testing list):**

| Category | Scenario(s) |
|---|---|
| Normal | Healthy contract, ~1.5 years from expiry (`>120 days`) |
| Upcoming | 45 days out (`31-60`), ~73 days out (`61-120`), 19 days out (`<30`) |
| Due/expired | Due exactly today (`days_to_expiry=0`), expired 61 days ago (`"expired"` bucket) |
| Negative/error | Missing contract, missing `end_date` evidence, invalid contract ID |
| Deterministic | Repeated identical calls produce identical results |

## Negative Tests

Missing contract (all 3 operations), missing `end_date`/`notice_period_days` evidence (reported, not fabricated), invalid/malformed contract ID.

## Security Tests

No new attack surface (ORM-only, no HTTP import) — verified by the same style of structural test used in Phases 5-7.

## Data/AI Evaluation — Partial, With an Explicit Gap

Same caveat as Phases 6-7: no live `crew.kickoff()` was run.

## Regression Tests

Full suite re-run and confirmed passing: **300 passed**. Phases 1–7 entirely unaffected.

## Manual Regression Checks

- `GET /health` → `200`

## Warnings

Same pre-existing warnings, now also from the Renewal Monitoring Agent's construction (71 total across the full suite; none from this project's own code — all either the 2 original Starlette/httpx/anyio warnings or CrewAI's internal deprecations).

## Exit Criteria

- Phase 8 tests passing: **42/42 — met.**
- Full regression suite passing: **300/300 — met.**
- `pip check` clean: **met.**
- `/health` confirmed working: **met.**
- No secrets committed: **met.**
- **Explicitly not met:** live-LLM verification.

## Approval Gate

Phase 8 is implemented and tested to the full extent possible without a live LLM. Per `CLAUDE.md`, Phase 9 requires its own approval before beginning — proceeding sequentially per this session's authorized multi-phase execution.
