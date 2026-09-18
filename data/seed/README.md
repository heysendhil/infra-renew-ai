# InfraRenew AI — Synthetic Data (Phase 3)

This directory documents the synthetic-data strategy. The executable generation/seeding code lives in the backend package (`backend/app/synthetic_data/`), not here — see [Where the code lives](#where-the-code-lives) below.

## Status

Phase 3, Task 3.1 established the **generation and seeding structure** and an initial 18-scenario catalog. Task 3.2 extended it to the full **enterprise-scale development dataset**: 40 scenarios (1 Asset each), generating **40 Assets / 37 Contracts / 33 Renewals** with seed `1` and the default reference date — within the 30–50 / 20–40 / 20–50 target ranges. All 7 asset categories, all 6 environments, all 6 lifecycle states, all 7 contract types, all 6 contract statuses, and all 6 renewal statuses are represented at least once (verified by `tests/test_synthetic_data_dataset_quality.py`), along with the 12 named business scenarios (A–L) the later analytical phases will need. Nothing here is loaded into any shared/production database automatically — seeding is always an explicit, separate step (see below).

## Synthetic data, not production data

Every record this system generates is entirely synthetic:

- No real customer, employee, or confidential information of any kind.
- No real credentials, API keys, or contact details.
- Vendor *names* may reference recognizable real infrastructure vendors (e.g. "NetApp", "Veeam", "AWS") for realism, but every asset/contract/renewal *record* attached to those names is synthetic and clearly generated, never a real deployment or agreement.
- The database this seeds is never a production database — see `docs/security-architecture.md` ("V1 uses simulated infrastructure data").

## Deterministic reference date

Scenario offsets ("renewal due in 15 days", "support expired 30 days ago") are computed against a **fixed reference date**, not `date.today()`, so the same generation call always produces the same concrete dates regardless of when it's actually run.

- Default: `2026-01-15` (`backend/app/synthetic_data/reference_date.py`)
- Override with the `DATA_REFERENCE_DATE` environment variable (`YYYY-MM-DD`) to regenerate a dataset anchored to a different point in time.

## Scenario catalog

`backend/app/synthetic_data/scenarios.py::SCENARIO_CATALOG` (40 scenarios, 1 Asset each) is built from three layers:

1. **The original 18 Task 3.1 scenarios** — healthy long-support assets, approaching/expired support and contracts, renewals due soon, long notice periods, high/low utilization, multi-contract assets, contract renewal history, production/DR/non-production environments, cloud/software/hardware renewal types, warranty expiration, a retired (decommissioned) asset with history, and an asset with legitimately incomplete optional information.
2. **11 Task 3.2 "gap-fill" scenarios** — closing specific coverage the original 18 didn't reach: End of Life, End of Support (approaching and already-past), and Retired lifecycle states; Staging, Development, and Test environments; Draft and Cancelled contract statuses; In Progress and Cancelled renewal statuses; a renewal due in the 60–90 day window.
3. **11 deterministically-generated "volume fill" scenarios** (`_build_fill_scenarios()`) — cycle through asset categories/environments (never the RNG `seed`) to reach realistic enterprise scale without any single category dominating, each with a straightforward Active contract (~2/3 of them) and short renewal history (~3/4 of those).

Each scenario is a declarative `ScenarioSpec` (category, environment, lifecycle status, date offsets, utilization ratio, contracts/renewals) — data, not a database row. `backend/app/synthetic_data/generator.py` turns a `ScenarioSpec` into concrete, constraint-valid in-memory records; `backend/app/synthetic_data/seed.py` persists them; `backend/app/synthetic_data/verification.py` provides read-only grouped-count queries for validating what was seeded.

### Actual dataset composition (seed=1, reference date 2026-01-15)

| | Count |
|---|---|
| Assets | 40 |
| Contracts | 37 |
| Renewals | 33 |

Asset category: Storage Array 10, NAS 9, SAN 7, Backup Appliance 6, Cloud Storage 3, Backup Software 3, Other Infrastructure 2.
Environment: Production 23, Non-production 8, Disaster Recovery 3, Staging 2, Development 2, Test 2.
Lifecycle: Active 33, Planned 2, End of Support 2, End of Life 1, Retired 1, Decommissioned 1.
Contract type: Support 20, Maintenance 9, Software License 3, Cloud Subscription 2, Warranty 1, Subscription 1, Other 1.
Contract status: Active 21, Expiring 9, Expired 3, Terminated 2, Draft 1, Cancelled 1.
Renewal status: Upcoming 12, Due 7, Renewed 8, Expired 4, In Progress 1, Cancelled 1.
1 asset has multiple contracts; 8 contracts have multiple renewal records; 3 assets are high-utilization (≥85%), 4 are low-utilization (<30%).

## Where the code lives

```
backend/app/synthetic_data/
    reference_date.py   # the deterministic "as of" date
    reference_data.py   # static synthetic reference lists (vendor names, capacity/cost ranges)
    scenarios.py         # ScenarioSpec / SCENARIO_CATALOG - the 18 scenarios, as data
    generator.py          # pure functions: ScenarioSpec -> in-memory generated records
    seed.py                # persists generated records via the existing SQLAlchemy session
```

The code lives inside `backend/` (not here) because it needs the backend's installed dependencies (SQLAlchemy, psycopg) and its ORM models (`backend/app/db/models/`) to run — `backend/` is already a self-contained Python project with its own virtual environment and test suite, so generation/seeding logic follows that same established pattern rather than introducing a second, parallel Python environment under the repository root.

## How to run the seed mechanism

Seeding is **never automatic** — it does not run on `import app.main`, on `import` of any model, on FastAPI startup, or during the normal test suite. It must be explicitly invoked:

```bash
cd backend
.venv/bin/python -m app.synthetic_data.seed              # seed the full 40-scenario dataset (skips anything already present)
.venv/bin/python -m app.synthetic_data.seed --reset       # delete previously-seeded synthetic rows, then reseed
.venv/bin/python -m app.synthetic_data.seed --seed 99     # use a different RNG seed for numeric magnitudes
```

This targets whatever `DATABASE_URL` the backend is configured with (see `backend/app/config.py`) — normally a local development PostgreSQL instance, never a production one; it prints the seed value, reference date, reset flag, and final asset/contract/renewal counts, and never logs `DATABASE_URL` or any connection details. Example output:

```
Seeding InfraRenew AI synthetic dataset: seed=1, reference_date=2026-01-15, reset=False, scenarios=40
Seed complete: 40 asset(s) inserted, 0 already present and skipped.
Database now holds: 40 assets, 37 contracts, 33 renewals.
```

## Idempotency

Each generated Asset's `name` is fully deterministic (derived from its scenario key, never from the RNG `seed`), so re-running the seed command looks up existing rows by that exact name set and **skips** anything already present rather than duplicating it. `--reset` deletes exactly the rows this seeder would have created (matched by that same deterministic name set, in FK-safe order: Renewals, then Contracts, then Assets) before reseeding — it never matches or deletes any other data, so it cannot touch unrelated or manually-entered records.

## Determinism vs. variation

Given the same `seed` integer and the same reference date, generation is byte-identical every run. A *different* `seed` value only changes the **magnitude** of numeric fields (exact capacity in TB, exact cost figures) within realistic, category-appropriate ranges — it never changes which scenarios exist, their identifiers, dates, or enum states. This keeps regenerated datasets reproducible for tests while still allowing controlled numeric variation when useful.
