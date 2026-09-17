# Phase 3 — Simulated Enterprise Data

_Status: **Completed**_

## Phase Objective

Per the master file: implement the tasks listed below for Phase 3 (Simulated Enterprise Data).

## Prerequisites

Phase 2 approved and complete.

## Tasks (as defined in the master file)

- **Task 3.1 — Asset dataset.** Create at least 50 simulated assets covering backup appliances, storage arrays, SAN, NAS, backup software, virtualization infrastructure, and cloud subscriptions, with varied vendors, expiry dates, utilization, criticality, EOL dates and costs.
- **Task 3.2 — Contract dataset.** Create at least 30 simulated contracts with current, expiring, auto-renewal, different notice periods, support levels and costs.
- **Task 3.3 — Capacity metrics.** Create historical capacity/utilization data: asset_id, measurement_date, capacity_tb, used_tb, utilization_percent, growth_tb.
- **Task 3.4 — Vendor lifecycle.** Create simulated EOL, EOS, support availability and upgrade-path data.

## Actual Implementation Sequence (as executed)

Documented here exactly as executed, with the master file's original task numbering preserved above for traceability.

The master file defines Phase 3 as 4 tasks: 3.1 Asset dataset (>=50 assets), 3.2 Contract dataset (>=30 contracts), 3.3 Capacity metrics (historical time-series), 3.4 Vendor lifecycle (EOL/EOS/support/upgrade-path dataset). What was **actually executed** used a different 2-task breakdown:
  - Session Task 3.1 ('Synthetic Dataset Design and Seed Structure') built the reusable generation/seeding *architecture* (scenario catalog, deterministic generator, idempotent seeder) rather than a static dataset - a different unit of work than any single master-file task.
  - Session Task 3.2 ('Generate the Enterprise Synthetic Dataset') produced one combined dataset of 40 Assets / 37 Contracts / 33 Renewals, not four separate per-entity datasets.
  - **Master Task 3.1's minimum of 'at least 50' assets was not met - actual count is 40** (within the separately agreed Task 3.2 target range of 30-50, but short of the master file's original minimum).
  - Master Task 3.2's minimum of 'at least 30' contracts **was met** (37 contracts).
  - **Master Task 3.3 ('Capacity metrics' - a historical time-series table: asset_id, measurement_date, capacity_tb, used_tb, utilization_percent, growth_tb) was never implemented.** Only point-in-time capacity fields exist on Asset; there is no historical growth series or dedicated table.
  - **Master Task 3.4 ('Vendor lifecycle' - a separate EOL/EOS/support-availability/upgrade-path dataset) was never implemented** as a separate dataset; only indirectly reflected via `Asset.lifecycle_status`/`Asset.support_end_date`.

## Dependencies

Depends on Phase 2's deliverables.

## Acceptance Criteria

Each master-file task above was reviewed against its own literal acceptance wording (e.g. "Add tests", "Add pagination where appropriate and API tests") and against the repository state at the time. See `understanding.md` in this directory for the discrepancy notes where actual execution diverged from the master file's original task boundaries.

## Definition of Done

- BUILD → TEST → EVALUATE cycle completed for each executed task (per `CLAUDE.md`).
- Full backend test suite passing at the time of completion (see `test.md` in this directory for exact counts).
- `pip check` clean; FastAPI app import/`/health` regression confirmed where applicable.
- Explicit human approval recorded (STOP-and-wait-for-approval was honored after each task).

## Human Approval Points

Every task in this phase was executed one at a time and stopped for explicit user approval before the next task began, per `CLAUDE.md`'s "Claude Code Operating Instructions" (STOP and wait for explicit approval).

## Expected Deliverables

- backend/app/synthetic_data/reference_date.py, reference_data.py, scenarios.py, generator.py, seed.py, verification.py
- backend/tests/test_synthetic_data_generator.py, test_synthetic_data_seed.py, test_synthetic_data_dataset_quality.py
- data/seed/README.md

## Commits

- No dedicated commit for this phase's later tasks (nothing has been committed since the Phase 0 baseline commit; see `git status` in the top-level repository).
