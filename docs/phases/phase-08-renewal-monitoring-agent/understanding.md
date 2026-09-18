# Phase 8 — Renewal Monitoring Agent

_Status: **COMPLETE (with the same documented LLM-execution limitation as Phases 6-7)**_

## Purpose

Phase 8 is defined in `INFRARENEW_AI_CLAUDE_CODE_TASKS.md`:

- **Task 8.1.** Implement deterministic: `days_to_expiry`, `notice_deadline`, `renewal_window`.
- **Task 8.2.** Create Renewal Monitoring Agent with configurable risk windows: `<30 days`, `31–60 days`, `61–120 days`, `>120 days`.

Both implemented — see `backend/app/tools/renewal_calculations.py`, `backend/app/tools/renewal_monitoring_tool.py`, `backend/app/agents/renewal_monitoring_agent.py`.

## What Was Implemented

- Three pure, deterministic date-math functions (Task 8.1): `days_to_expiry()`, `compute_notice_deadline()`, `renewal_window()` — no database access, no CrewAI dependency, directly unit-testable.
- `RenewalMonitoringTool` — a CrewAI `BaseTool` wrapping those functions with real `Contract` data access (the master file's Task 8.1 doesn't use the word "Tool," but Task 8.2 explicitly requires an Agent, and per the established Agent/Tool architecture an Agent needs a Tool to reach the database — this is documented as a design decision, not treated as a literal master-file requirement).
- `build_renewal_monitoring_agent()`/`build_renewal_monitoring_task()` (Task 8.2) — Agent + Task with a structured `RenewalRiskAssessment` output and configurable risk-window boundaries.

## Design Decisions Resolved During Implementation

- **Boundary ambiguity at exactly 30 days:** the four named windows ("<30", "31-60", "61-120", ">120") leave day 30 covered by neither "<30" nor "31-60" literally. Resolved: the lower bucket is inclusive (`days_remaining <= 30` → `"<30 days"`) — documented in the calculation module's own docstring, not silently assumed.
- **Expired is a distinct bucket:** a negative `days_to_expiry` (past due) returns `"expired"`, not `"<30 days"` — conflating "expires soon" with "already expired" would misrepresent risk.
- **"Configurable risk windows"** (Task 8.2's own wording) is implemented literally: `renewal_window()` takes a `boundaries` tuple (default `(30, 60, 120)`), and `RenewalMonitoringTool`'s CrewAI input schema exposes `urgent_boundary`/`high_boundary`/`medium_boundary` fields so an agent invocation can override them.
- **`reference_date` defaults to `date.today()`** for real operational use (unlike Phase 3's synthetic-data generator, which deliberately used a *fixed* reference date for reproducible test data) — but every test in this phase passes an explicit `reference_date` to stay fully deterministic and avoid depending on the real clock.
- **Operates at the Contract level** (`Contract.end_date`, `Contract.notice_period_days`), not the Renewal level — every Contract has these fields whether or not a Renewal record exists yet for it.

## Architecture (as built)

```
crewai.Task (build_renewal_monitoring_task)
        ↓ agent=
crewai.Agent (build_renewal_monitoring_agent) — tools=[RenewalMonitoringTool]
        ↓
RenewalMonitoringTool._run() → SQLAlchemy → Contract ORM
        ↓ (delegates the actual math to)
renewal_calculations.py — pure functions, no DB, no CrewAI
```

## Actual Files Created

- `backend/app/tools/renewal_calculations.py`
- `backend/app/tools/renewal_monitoring_tool.py`
- `backend/app/agents/renewal_monitoring_agent.py`
- `backend/tests/test_renewal_calculations.py`
- `backend/tests/test_renewal_monitoring_tool.py`
- `backend/tests/test_renewal_monitoring_agent.py`
- `backend/tests/test_renewal_monitoring_evaluation_scenarios.py`

No existing file was modified.

## Known Limitation — Live LLM Agent Execution Was Not Tested (unchanged from Phases 6-7)

Same as before: no LLM API key configured, so `crew.kickoff()` was not run. Construction/wiring/schema is fully verified (14 tests); live reasoning is not.

## Evaluation — What Was Actually Tested

This session's explicit Phase 8 testing requirement ("normal renewal scenarios, upcoming renewals, due/expired scenarios, negative/error cases, deterministic behavior") is covered by 10 scenarios in `test_renewal_monitoring_evaluation_scenarios.py`: a healthy far-out contract; three "upcoming" scenarios (one per non-urgent window); due-today and expired contracts; a missing contract, a contract with missing evidence, and an invalid ID (negative/error cases); and a deterministic-repeated-call check. All exercise `RenewalMonitoringTool` directly, since live-Agent reasoning cannot be tested here.

## Security — Reviewed for This Phase's Actual Scope

No new attack surface: `RenewalMonitoringTool` is ORM-only (no raw SQL), has no HTTP/network import, and the pure calculation functions have no side effects at all (they don't even touch a database).

## Scope

Exactly Tasks 8.1 and 8.2, as implemented.

## Out of Scope (confirmed not implemented in this phase)

Capacity & Utilization (Phase 9), Vendor Intelligence (Phase 10), the Crew (Phase 16), the Flow (Phase 17), any Renewal API endpoints, any modification to the `Renewal` ORM model (this phase reads `Contract` fields, not `Renewal.renewal_due_date`/`Renewal.notice_deadline`, which already exist from Phase 2.3 but weren't touched here).

## Dependencies

Phase 7 (`ContractTool`/Agent pattern) — reused as the architectural template. Phase 2 (`Contract` ORM model) — satisfied, unchanged.

## Future Considerations

A future phase could extend `RenewalMonitoringTool` to also assess existing `Renewal` records (using their own stored `renewal_due_date`/`notice_deadline`) rather than only computing fresh values from `Contract.end_date` — not built now, to keep this phase's scope to exactly Task 8.1's three named functions.
