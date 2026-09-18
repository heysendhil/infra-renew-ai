# Phase 9 — Capacity & Utilization

_Status: **COMPLETE (with the same documented LLM-execution limitation as Phases 6-8, plus a documented data-availability gap)**_

## Purpose

Phase 9 is defined in `INFRARENEW_AI_CLAUDE_CODE_TASKS.md`:

- **Task 9.1 — Capacity Tool.** Implement: `get_current_capacity()`, `get_utilization()`, `get_historical_growth()`, `calculate_growth_rate()`, `forecast_capacity()`. Deterministic calculations should not require an LLM.
- **Task 9.2 — Capacity Agent.** Analyze utilization, growth, projected requirement, capacity risk and renewal implications. Never invent missing metrics.
- **Task 9.3 — Capacity evaluation.** Test low utilization, high utilization, rapid growth, no history, missing capacity and invalid metrics.

All three implemented.

## A Real Dependency Gap, Handled Exactly as Instructed — No Historical Capacity Data Exists

**This is the most important fact about this phase.** The `Asset` ORM model (Phase 2.2) has only point-in-time capacity fields (`capacity_total`, `capacity_usable`, `capacity_utilized`). Master Task 3.3 ("Capacity metrics" — a historical time-series table: `asset_id`, `measurement_date`, `capacity_tb`, `used_tb`, `utilization_percent`, `growth_tb`) was **never implemented** — this was already documented as a gap in Phase 3's own documentation.

Per this session's explicit instruction for this phase — *"Do not invent a historical capacity metrics model if the master task does not require implementing one at this phase... Do not silently change the architecture"* — **no historical table was added.** Instead:

- `get_current_capacity()` and `get_utilization()` are fully functional — they only need the Asset's existing point-in-time fields, which are real.
- `calculate_growth_rate()` and `forecast_capacity()` are implemented as genuine, fully-working, directly-testable pure math functions — they just require the *caller* to supply data points (there is nothing in the schema to look them up from automatically).
- `get_historical_growth()` — the asset-ID-based, tool-level lookup — **always reports evidence unavailable, honestly, for every asset**, because that is the literal truth of the current schema. This is not a partial implementation; it is the correct, complete implementation given what the schema actually contains, and it directly satisfies Task 9.3's own explicit "no history" test case.

## Architecture (as built)

```
crewai.Task (build_capacity_task)
        ↓ agent=
crewai.Agent (build_capacity_agent) — tools=[CapacityTool]
        ↓
CapacityTool._run()
    ├── get_current_capacity/get_utilization/get_historical_growth → SQLAlchemy → Asset ORM
    └── calculate_growth_rate/forecast_capacity → capacity_calculations.py (pure math, no DB)
```

## Design Decisions Resolved During Implementation

- **Utilization formula:** `utilized / usable * 100` — the same definition already used by `app/synthetic_data/verification.py`'s `high_utilization_assets`/`low_utilization_assets` (Phase 3), kept consistent rather than introducing a second definition (e.g. `utilized / total`).
- **Growth rate model:** simple linear rate — `(current - previous) / previous / periods` — not compounding/exponential, since the master file specifies no particular model; documented in the calculation module.
- **Forecast model:** simple linear projection — `current * (1 + rate * periods_ahead)` — same rationale.
- **Division-by-zero safety:** `utilization_percent()` returns `None` (not an exception) when `usable` is `0` or missing — treated as "evidence unavailable," not a crash.

## Actual Files Created

- `backend/app/tools/capacity_calculations.py`
- `backend/app/tools/capacity_tool.py`
- `backend/app/agents/capacity_agent.py`
- `backend/tests/test_capacity_calculations.py`
- `backend/tests/test_capacity_tool.py`
- `backend/tests/test_capacity_agent.py`
- `backend/tests/test_capacity_evaluation_scenarios.py`

No existing file was modified. No new database table or column was added.

## Known Limitation — Live LLM Agent Execution Was Not Tested (unchanged from Phases 6-8)

Same as before: no LLM API key configured, `crew.kickoff()` was not run. `CapacityAssessment`'s structured output explicitly separates `utilization_evidence_available` from `growth_evidence_available` so an agent (once run live) cannot conflate "I have current utilization data" with "I have a growth trend" — but this separation itself is untested against a live model.

## Task 9.3 Evaluation — What Was Actually Tested

12 scenarios cover all six named categories: low utilization (7.5%) and high utilization (95%) against real seeded data; rapid growth (80% per period) via `calculate_growth_rate()` given explicit data points (since no historical series exists to source them from automatically — this is the honest way to test "rapid growth" without fabricating a database table); no history (explicit `evidence_available=False` for a fully-populated asset); missing capacity (both a fully-missing-data asset and a fully-missing asset); and invalid metrics (invalid UUID, zero previous value, negative forecast period, zero usable capacity not causing a divide-by-zero crash).

## Security — Reviewed for This Phase's Actual Scope

Same guarantees as Phases 5-8: ORM-only, no raw SQL, no HTTP import, pure calculation functions have no side effects.

## Scope

Exactly Tasks 9.1–9.3, as implemented.

## Out of Scope (confirmed not implemented in this phase)

Vendor Intelligence (Phase 10), any historical capacity metrics table (explicitly not added, per this phase's instructions), the Crew (Phase 16), the Flow (Phase 17), any Capacity API endpoints.

## Dependencies

Phase 2 (`Asset` ORM model) — satisfied, unchanged. Phase 5-8's Tool/Agent pattern — reused as the architectural template.

## Future Considerations

If a future phase is explicitly authorized to implement Master Task 3.3 (the historical capacity metrics table), `get_historical_growth()` should be revisited to actually query it — at that point its current "always unavailable" behavior would correctly change to "unavailable only when a specific asset genuinely has no history."
