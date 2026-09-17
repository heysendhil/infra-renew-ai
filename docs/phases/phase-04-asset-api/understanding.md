# Phase 4 — Asset Inventory API

_Phase 4 Status: **COMPLETE**_
_Task 4.1 Status: **APPROVED**_

## Purpose

Phase 4 (Asset Inventory API) is defined in `INFRARENEW_AI_CLAUDE_CODE_TASKS.md` under "# Phase 4 — Asset Inventory API":

- **Task 4.1 — Asset Inventory API.** Implement GET /assets, GET /assets/{asset_id}, GET /assets/vendor/{vendor}, GET /assets/type/{asset_type}. Add pagination where appropriate and API tests.

Task 4.1 has been implemented exactly as specified and approved. This document now describes working code, not a plan — see `backend/app/api/assets.py`, `backend/app/schemas/asset.py`, and `backend/tests/test_asset_api.py`.

## Business Context

This phase serves InfraRenew AI's overall goal: evidence-based, human-approved infrastructure renewal recommendations (see `docs/human-in-the-loop.md`). It sat at position 4 in the master file's phase sequence, depending on every phase before it being complete and approved (Phase 2's `Asset` model, Phase 3's synthetic-data generation capability). It is now the first working FastAPI surface beyond `/health` — proof that the FastAPI ↔ SQLAlchemy ↔ Asset-model wiring works end-to-end before Phase 5 builds a CrewAI tool on top of the same data.

## What This Phase Builds

Four read-only endpoints, backed by a real database query path:

- `GET /assets` — paginated list of all assets
- `GET /assets/{asset_id}` — a single asset by UUID
- `GET /assets/vendor/{vendor}` — assets filtered by vendor
- `GET /assets/type/{asset_type}` — assets filtered by category

Plus the supporting pieces the master file's one-line task implies but doesn't spell out: a Pydantic response schema, pagination validation, 404/422 error semantics, and API-level tests.

## Actual Architecture

```
FastAPI route (backend/app/api/assets.py)
    ↓
Depends(get_db)                      — backend/app/db/session.py, wired into an endpoint for the first time
    ↓
SQLAlchemy query on Asset            — db.query(Asset)... / db.get(Asset, asset_id)
    ↓
Asset ORM model                      — backend/app/db/models/asset.py (unchanged)
    ↓
Pydantic AssetRead (from_attributes) — backend/app/schemas/asset.py
    ↓
JSON response
```

`get_db()` existed since Phase 2 but was never actually used by an endpoint until this task — every prior phase's report explicitly left it "for future endpoints." Task 4.1 is that future endpoint.

## Why the API layer is separated from the SQLAlchemy ORM model

`AssetRead` (a Pydantic model, not the SQLAlchemy `Asset` class) is the API contract. Route handlers return ORM objects internally, but FastAPI's `response_model=AssetRead` / `list[AssetRead]` re-serializes every response through it. This matters for three concrete reasons, not just convention:

1. **The ORM model is allowed to evolve independently of the API.** A future Phase 2.x change to `Asset` (a renamed column, an added relationship) doesn't silently change the API's JSON shape unless `AssetRead` is deliberately updated too.
2. **No accidental exposure of ORM internals.** SQLAlchemy instances carry lazy-loading proxies, relationship collections, and session state that must never be serialized directly — returning them as-is would risk leaking implementation details or triggering unwanted lazy queries during serialization.
3. **A single, explicit definition of what "the Asset API returns" means.** `AssetRead` enumerates exactly the 25 fields the API exposes, typed for UUID, the four Asset enums (`AssetCategory`/`Environment`/`LifecycleStatus`/`ActiveStatus`), dates, nullable numerics, and timestamps — reviewable in one place without reading the ORM model.

## Key Concepts

Per `CLAUDE.md`'s Global Safety Rules: evidence over assumptions; deterministic tools for deterministic calculations; no hallucinated infrastructure data; small, testable components. This phase has no LLM/agent involvement at all — every response is a direct, deterministic database read.

## Actual Design Decisions

- **Pydantic v2 `AssetRead`** with `model_config = ConfigDict(from_attributes=True)` — lets FastAPI serialize SQLAlchemy `Asset` instances directly through the schema.
- **Strictly read-only** — no POST/PUT/PATCH/DELETE exist on `/assets*`; confirmed both by manual method checks (405) and an OpenAPI-schema-level test that no write method is registered on any `/assets` path.
- **Pagination**: `limit`/`offset` query parameters. Default `limit=50`, maximum `limit=200` (`422` outside `1–200`), `offset` must be `≥0` (`422` if negative). No cursor pagination, per instruction.
- **Deterministic ordering**: all list endpoints order by `Asset.name, Asset.id` — `id` as a tiebreaker since `name` has no uniqueness constraint on the model.
- **UUID validation**: `asset_id` is typed `uuid.UUID` in the route signature, so FastAPI/Pydantic rejects a malformed UUID with `422` automatically — no custom validation code.
- **404 for a nonexistent asset**: `GET /assets/{asset_id}` returns `404 {"detail": "Asset not found"}` when `db.get(Asset, asset_id)` returns `None`.
- **Empty list, not an error, for no matches**: both `GET /assets/vendor/{vendor}` and `GET /assets/type/{asset_type}` return `200 []` when nothing matches.
- **`asset_type` maps to `Asset.category`**: the master file's route text (`/assets/type/{asset_type}`) was kept exactly as written, even though the underlying ORM column is named `category`, not `asset_type` — the path parameter is translated internally via `AssetCategory(asset_type)`. An unrecognized/invalid value is treated the same as a recognized category with zero matches (`200 []`), not a `422` — chosen deliberately so the vendor and type filters behave consistently (see `plan.md` for the full rationale).
- **No authentication/RBAC** at this phase — not requested by Task 4.1, and no auth layer exists anywhere in the repository yet.
- **No CrewAI, agents, RAG, or frontend changes** — this is a plain data-access API; the CrewAI `AssetInventoryTool` that will eventually sit in front of similar queries is Phase 5's responsibility, not this one's.

## Scope

Exactly Task 4.1's four endpoints, their pagination, and their tests. Nothing else was added.

## Out of Scope

Everything in Phase 5 and later (the `AssetInventoryTool`, agents, CrewAI, RAG). Contract and Renewal API endpoints (planned for Phase 18, not this phase). Authentication/RBAC. Database migrations. PostgreSQL provisioning.

## Dependencies

Phase 2 (Asset ORM model, `get_db()` session foundation) and Phase 3 (synthetic-data generation capability) — both satisfied by existing code. Note: Phase 3's dataset exists only as generation/seeding *code*; no live database currently holds seeded data (see the PostgreSQL limitation below).

## Known Limitation — PostgreSQL Is Not Provisioned

The local PostgreSQL service has not been provisioned in this development environment. A direct manual `GET /assets` request against the real, running application (using the default `DATABASE_URL`, with no test override) returns a `500` response, and the server log confirms the exact cause: `psycopg.OperationalError: connection to server at "127.0.0.1", port 5432 failed: Connection refused`. This is an **environment/infrastructure limitation, not an application defect** — the routing, query logic, and serialization are all independently verified correct by the automated test suite, which uses the existing SQLite test fixture (`backend/tests/conftest.py`) instead of a live PostgreSQL server and passed all 17 new tests plus the full 156-test regression suite. No persistent, production-like dataset currently exists behind this API; provisioning PostgreSQL and running the Phase 3 seed CLI against it remains future work, out of scope for Task 4.1.

## Future Considerations

Phase 5 will add a deterministic `AssetInventoryTool` for CrewAI agents to call — it is expected to reuse the same underlying query patterns established here (`_ordered_assets`, filter-by-vendor/category), but as direct Python function calls rather than HTTP endpoints. Later, Phase 18 will introduce a broader FastAPI surface (`/assets`, `/contracts`, `/renewals/upcoming`, `/vendors`, investigation/recommendation endpoints) — the master file does not clarify whether that `/assets` route is meant to replace, extend, or simply coexist with this phase's `/assets`; that ambiguity remains unresolved and should be addressed when Phase 18 is planned.
