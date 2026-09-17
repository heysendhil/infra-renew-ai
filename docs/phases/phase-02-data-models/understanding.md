# Phase 2 — Data Model

_Status: **Completed**_

## Purpose

Phase 2 (Data Model) is defined in `INFRARENEW_AI_CLAUDE_CODE_TASKS.md` under "# Phase 2 — Data Model". Its tasks, as written in the master file, are:

- **Task 2.1 — Asset model.** Create Pydantic and SQLAlchemy models for Asset (asset_id, asset_type, vendor, model, serial_number, location, environment, capacity_tb, used_tb, utilization_percent, purchase_date, warranty_end_date, support_end_date, contract_id, annual_cost, currency, business_criticality, application_owner, technical_owner, eol_date, eos_date). Add tests.
- **Task 2.2 — Contract model.** Fields: contract_id, vendor, asset_id, contract_type, start_date, end_date, annual_cost, currency, notice_period_days, auto_renewal, support_level, sla. Add tests.
- **Task 2.3 — Vendor model.** Fields: vendor_id, name, category, support_url, lifecycle_notes.
- **Task 2.4 — Renewal model.** Fields: renewal_id, asset_id, contract_id, renewal_date, notice_deadline, status, risk_level, estimated_cost.
- **Task 2.5 — PostgreSQL integration.** Configure SQLAlchemy and PostgreSQL; create a migration/schema mechanism; add database connectivity tests. Do not add production credentials.

## Business Context

InfraRenew AI exists to give infrastructure/renewal teams evidence-based recommendations for asset lifecycle, contract, and renewal decisions without ever autonomously executing a commercial or production-changing action (see `docs/human-in-the-loop.md`). Phase 2 is one step in the "Build → Test → Evaluate → Approve → Next Task" methodology (`CLAUDE.md`) that gets the platform to that point.

## What This Phase Builds

Per the repository's actual history, this phase built:

- backend/app/db/base.py (SQLAlchemy DeclarativeBase)
- backend/app/db/session.py (get_engine, SessionLocal, get_db)
- backend/app/db/models/enums.py (AssetCategory, Environment, LifecycleStatus, ActiveStatus, ContractType, ContractStatus, RenewalStatus)
- backend/app/db/models/asset.py, contract.py, renewal.py
- backend/tests/test_db_foundation.py, test_asset_model.py, test_contract_model.py, test_renewal_model.py, test_phase2_integration.py, conftest.py

## Why It Matters

Every later phase (Contract Intelligence, Renewal Monitoring, Risk Assessment, Cost Optimization, the CrewAI agents/Crew/Flow, and the FastAPI/Next.js layers) depends on the foundation this phase establishes being correct, deterministic, and evidence-honest. Errors introduced here propagate into every agent that queries this data later.

## Architecture Context

See `docs/architecture.md` (system architecture), `docs/data-architecture.md` (PostgreSQL/ChromaDB split and entity design), and `docs/security-architecture.md` for how this phase's output fits the overall system. This phase operates strictly below the CrewAI/Agent layer — no LLM, agent, or business logic exists yet at this point in the build.

## Key Concepts

- **Evidence over assumptions** and **no invented data** (`CLAUDE.md` Global Safety Rules) apply from this phase onward.
- **Deterministic tools/data for deterministic operations** — nothing in this phase depends on an LLM.

## Learning Objectives

Understand exactly what exists in the repository at the end of this phase, and where it diverges from the master file's original task breakdown (see Scope/Dependencies below) — so later phases build on accurate ground truth, not an idealized plan.

## Scope

Exactly the tasks and files listed above, as actually implemented.

## Out of Scope

Any phase numbered higher than 2 in the master file. No agents, tools, CrewAI, RAG, ChromaDB, API endpoints beyond `/health`, or frontend business logic exist yet.

## Dependencies

Phase 1 and all phases before it.

## Future Considerations — Discrepancies vs. the Master File

The master file defines Phase 2 as 5 tasks: 2.1 Asset model, 2.2 Contract model, 2.3 Vendor model, 2.4 Renewal model, 2.5 PostgreSQL integration. What was **actually executed** in-session used a different 4-task breakdown, explicitly redefined at each step:

  - Session Task 2.1 ('Database/Data Model Foundation') built the engine/session foundation - overlaps with master Task 2.5's intent (PostgreSQL/SQLAlchemy wiring), done first rather than last. No Alembic/migration tool was set up, so master Task 2.5's 'migration/schema mechanism' is not satisfied.

  - Session Task 2.2 ('Core Asset Data Models') satisfies the *intent* of master Task 2.1 ('Asset model'), but with a redesigned field set: `category` instead of `asset_type`; `capacity_total`/`capacity_unit`/`capacity_usable`/`capacity_utilized` instead of `capacity_tb`/`used_tb`/`utilization_percent`; `lifecycle_status` enum instead of `eol_date`/`eos_date`; a single `business_owner` instead of separate `application_owner`/`technical_owner`; no `business_criticality` field (explicitly deferred to the future Risk Assessment phase); no `contract_id` column on Asset (the FK runs Contract -> Asset, not the reverse).

  - Session Task 2.3 ('Contract and Renewal Data Models') combines master Task 2.2 ('Contract model') and master Task 2.4 ('Renewal model') into a single executed task, again with an expanded/redesigned field set.

  - Session Task 2.4 ('Complete Data Model Validation and Baseline') is **not a task defined in the master file at all** - it was inserted as an additional hardening/review step, which found and fixed 2 genuine defects (a redundant duplicate index, a duplicated test fixture).

  - **Master Task 2.3 ('Vendor model') was never implemented.** Vendor remains a plain `vendor_name` string field on Contract; standing instructions explicitly stated 'Do not create Vendor as a separate entity yet.'

  - **Master Task 2.5 ('PostgreSQL integration') as a dedicated task was never separately implemented** - no formal migration mechanism exists; only the base engine/session wiring from session Task 2.1 exists.

## Actual Test Results

82 passed at the end of Phase 2 (Task 2.4 validation pass). `pip check` clean. No live PostgreSQL server required to import the app or run tests.
