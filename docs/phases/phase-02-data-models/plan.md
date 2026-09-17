# Phase 2 — Data Model

_Status: **Completed**_

## Phase Objective

Per the master file: implement the tasks listed below for Phase 2 (Data Model).

## Prerequisites

Phase 1 approved and complete.

## Tasks (as defined in the master file)

- **Task 2.1 — Asset model.** Create Pydantic and SQLAlchemy models for Asset (asset_id, asset_type, vendor, model, serial_number, location, environment, capacity_tb, used_tb, utilization_percent, purchase_date, warranty_end_date, support_end_date, contract_id, annual_cost, currency, business_criticality, application_owner, technical_owner, eol_date, eos_date). Add tests.
- **Task 2.2 — Contract model.** Fields: contract_id, vendor, asset_id, contract_type, start_date, end_date, annual_cost, currency, notice_period_days, auto_renewal, support_level, sla. Add tests.
- **Task 2.3 — Vendor model.** Fields: vendor_id, name, category, support_url, lifecycle_notes.
- **Task 2.4 — Renewal model.** Fields: renewal_id, asset_id, contract_id, renewal_date, notice_deadline, status, risk_level, estimated_cost.
- **Task 2.5 — PostgreSQL integration.** Configure SQLAlchemy and PostgreSQL; create a migration/schema mechanism; add database connectivity tests. Do not add production credentials.

## Actual Implementation Sequence (as executed)

Documented here exactly as executed, with the master file's original task numbering preserved above for traceability.

The master file defines Phase 2 as 5 tasks: 2.1 Asset model, 2.2 Contract model, 2.3 Vendor model, 2.4 Renewal model, 2.5 PostgreSQL integration. What was **actually executed** in-session used a different 4-task breakdown, explicitly redefined at each step:
  - Session Task 2.1 ('Database/Data Model Foundation') built the engine/session foundation - overlaps with master Task 2.5's intent (PostgreSQL/SQLAlchemy wiring), done first rather than last. No Alembic/migration tool was set up, so master Task 2.5's 'migration/schema mechanism' is not satisfied.
  - Session Task 2.2 ('Core Asset Data Models') satisfies the *intent* of master Task 2.1 ('Asset model'), but with a redesigned field set: `category` instead of `asset_type`; `capacity_total`/`capacity_unit`/`capacity_usable`/`capacity_utilized` instead of `capacity_tb`/`used_tb`/`utilization_percent`; `lifecycle_status` enum instead of `eol_date`/`eos_date`; a single `business_owner` instead of separate `application_owner`/`technical_owner`; no `business_criticality` field (explicitly deferred to the future Risk Assessment phase); no `contract_id` column on Asset (the FK runs Contract -> Asset, not the reverse).
  - Session Task 2.3 ('Contract and Renewal Data Models') combines master Task 2.2 ('Contract model') and master Task 2.4 ('Renewal model') into a single executed task, again with an expanded/redesigned field set.
  - Session Task 2.4 ('Complete Data Model Validation and Baseline') is **not a task defined in the master file at all** - it was inserted as an additional hardening/review step, which found and fixed 2 genuine defects (a redundant duplicate index, a duplicated test fixture).
  - **Master Task 2.3 ('Vendor model') was never implemented.** Vendor remains a plain `vendor_name` string field on Contract; standing instructions explicitly stated 'Do not create Vendor as a separate entity yet.'
  - **Master Task 2.5 ('PostgreSQL integration') as a dedicated task was never separately implemented** - no formal migration mechanism exists; only the base engine/session wiring from session Task 2.1 exists.

## Dependencies

Depends on Phase 1's deliverables.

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

- backend/app/db/base.py (SQLAlchemy DeclarativeBase)
- backend/app/db/session.py (get_engine, SessionLocal, get_db)
- backend/app/db/models/enums.py (AssetCategory, Environment, LifecycleStatus, ActiveStatus, ContractType, ContractStatus, RenewalStatus)
- backend/app/db/models/asset.py, contract.py, renewal.py
- backend/tests/test_db_foundation.py, test_asset_model.py, test_contract_model.py, test_renewal_model.py, test_phase2_integration.py, conftest.py

## Commits

- No dedicated commit for this phase's later tasks (nothing has been committed since the Phase 0 baseline commit; see `git status` in the top-level repository).
