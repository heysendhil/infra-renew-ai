# Phase 3 — Simulated Enterprise Data

_Status: **Completed**_

## Purpose

Phase 3 (Simulated Enterprise Data) is defined in `INFRARENEW_AI_CLAUDE_CODE_TASKS.md` under "# Phase 3 — Simulated Enterprise Data". Its tasks, as written in the master file, are:

- **Task 3.1 — Asset dataset.** Create at least 50 simulated assets covering backup appliances, storage arrays, SAN, NAS, backup software, virtualization infrastructure, and cloud subscriptions, with varied vendors, expiry dates, utilization, criticality, EOL dates and costs.
- **Task 3.2 — Contract dataset.** Create at least 30 simulated contracts with current, expiring, auto-renewal, different notice periods, support levels and costs.
- **Task 3.3 — Capacity metrics.** Create historical capacity/utilization data: asset_id, measurement_date, capacity_tb, used_tb, utilization_percent, growth_tb.
- **Task 3.4 — Vendor lifecycle.** Create simulated EOL, EOS, support availability and upgrade-path data.

## Business Context

InfraRenew AI exists to give infrastructure/renewal teams evidence-based recommendations for asset lifecycle, contract, and renewal decisions without ever autonomously executing a commercial or production-changing action (see `docs/human-in-the-loop.md`). Phase 3 is one step in the "Build → Test → Evaluate → Approve → Next Task" methodology (`CLAUDE.md`) that gets the platform to that point.

## What This Phase Builds

Per the repository's actual history, this phase built:

- backend/app/synthetic_data/reference_date.py, reference_data.py, scenarios.py, generator.py, seed.py, verification.py
- backend/tests/test_synthetic_data_generator.py, test_synthetic_data_seed.py, test_synthetic_data_dataset_quality.py
- data/seed/README.md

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

Any phase numbered higher than 3 in the master file. No agents, tools, CrewAI, RAG, ChromaDB, API endpoints beyond `/health`, or frontend business logic exist yet.

## Dependencies

Phase 2 and all phases before it.

## Future Considerations — Discrepancies vs. the Master File

The master file defines Phase 3 as 4 tasks: 3.1 Asset dataset (>=50 assets), 3.2 Contract dataset (>=30 contracts), 3.3 Capacity metrics (historical time-series), 3.4 Vendor lifecycle (EOL/EOS/support/upgrade-path dataset). What was **actually executed** used a different 2-task breakdown:

  - Session Task 3.1 ('Synthetic Dataset Design and Seed Structure') built the reusable generation/seeding *architecture* (scenario catalog, deterministic generator, idempotent seeder) rather than a static dataset - a different unit of work than any single master-file task.

  - Session Task 3.2 ('Generate the Enterprise Synthetic Dataset') produced one combined dataset of 40 Assets / 37 Contracts / 33 Renewals, not four separate per-entity datasets.

  - **Master Task 3.1's minimum of 'at least 50' assets was not met - actual count is 40** (within the separately agreed Task 3.2 target range of 30-50, but short of the master file's original minimum).

  - Master Task 3.2's minimum of 'at least 30' contracts **was met** (37 contracts).

  - **Master Task 3.3 ('Capacity metrics' - a historical time-series table: asset_id, measurement_date, capacity_tb, used_tb, utilization_percent, growth_tb) was never implemented.** Only point-in-time capacity fields exist on Asset; there is no historical growth series or dedicated table.

  - **Master Task 3.4 ('Vendor lifecycle' - a separate EOL/EOS/support-availability/upgrade-path dataset) was never implemented** as a separate dataset; only indirectly reflected via `Asset.lifecycle_status`/`Asset.support_end_date`.

## Actual Test Results

139 passed at the end of Phase 3 (Task 3.2). Full 40-scenario catalog generates and seeds deterministically; idempotency, reset, and transaction-rollback behavior all verified against a throwaway SQLite database.
