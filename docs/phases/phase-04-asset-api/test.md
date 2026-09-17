# Phase 4 — Asset Inventory API

_Phase 4 Status: **COMPLETE**_

## Testing Objective

Verify that Task 4.1's four Asset Inventory endpoints behave exactly as specified, remain strictly read-only, and do not regress any earlier phase. **Achieved.**

## Test Strategy

Automated pytest via FastAPI's `TestClient`, reusing the existing `db_session` fixture (`backend/tests/conftest.py` — an in-memory, foreign-key-enforced SQLite database) wired into the app through `app.dependency_overrides[get_db]`. No automated test touches a live PostgreSQL server or makes a real LLM call. Manual `curl` checks against a running `uvicorn` process supplemented the automated suite for `/health`, `/docs`, and `/openapi.json`.

## Test Results

### Task 4.1 API tests
```
backend/.venv/bin/python -m pytest tests/test_asset_api.py -v
17 passed
```

### Full backend regression
```
backend/.venv/bin/python -m pytest -v
156 passed, 2 warnings in 1.10s
```
139 pre-existing (Phases 1–3) + 17 new — nothing broken.

## Unit / Integration Test Coverage

| Area | Test(s) |
|---|---|
| `GET /assets` with seeded data | `test_list_assets_returns_seeded_assets` |
| Pagination (valid pages, `limit`, `offset`) | `test_list_assets_pagination_limit_and_offset`, `test_list_assets_default_limit_is_used_when_omitted` |
| Deterministic ordering | `test_list_assets_deterministic_ordering` |
| `GET /assets/{asset_id}` — existing asset | `test_get_asset_by_id_existing` |
| `GET /assets/{asset_id}` — nonexistent asset → 404 | `test_get_asset_by_id_nonexistent_returns_404` |
| `GET /assets/{asset_id}` — invalid UUID → 422 | `test_get_asset_by_id_invalid_uuid_returns_422` |
| Vendor filter — match | `test_list_assets_by_vendor_matches` |
| Vendor filter — no match → `[]` | `test_list_assets_by_vendor_no_matches_returns_empty_list` |
| Type filter — match | `test_list_assets_by_type_matches` |
| Type filter — no match → `[]` | `test_list_assets_by_type_no_matches_returns_empty_list` |
| Type filter — invalid/unrecognized category → `[]`, not an error | `test_list_assets_by_invalid_type_returns_empty_list_not_error` |
| Invalid `limit` (0, negative, over max) → 422 | `test_list_assets_invalid_limit_is_rejected` |
| Invalid `offset` (negative) → 422 | `test_list_assets_invalid_offset_is_rejected` |
| Pydantic serialization correctness (UUID, enums, dates, numerics, nullables, JSON-serializability) | `test_list_assets_response_matches_schema_and_is_json_serializable` |
| Read-only confirmation (405 on POST/PUT/PATCH/DELETE) | `test_assets_endpoints_are_read_only` |
| OpenAPI-level confirmation of no write methods on `/assets*` | `test_openapi_schema_registers_no_write_operations_on_assets` |

## Negative Tests

Covered above: invalid UUID (422), nonexistent asset (404), invalid pagination values (422), and no-match filters (200 `[]` rather than an error) — matching the master file's own minimal spec for this task; nothing beyond it was invented.

## Security Tests

Not applicable at this phase — no authentication, RBAC, LLM, or document ingestion exists here. (Security/AI-safety testing is Phase 23's dedicated responsibility.)

## Data/AI Evaluation

Not applicable — no LLM, agent, or RAG component is involved in this phase.

## Regression Tests

Full suite re-run and confirmed passing: **156 passed**. All prior phases' tests (Phase 1's `/health`, Phase 2's Asset/Contract/Renewal model tests, Phase 3's synthetic-data generator/seed/quality tests) continue to pass unmodified.

## Manual FastAPI Regression

- `GET /health` → `200 {"status":"healthy"}`
- `GET /docs` → `200`
- `GET /openapi.json` → `200`

OpenAPI schema confirmed to register exactly these paths, all `GET`-only:
- `/health`
- `/assets`
- `/assets/{asset_id}`
- `/assets/vendor/{vendor}`
- `/assets/type/{asset_type}`

## Known PostgreSQL Limitation (not a defect)

A manual `curl GET /assets` against the real running application (no test override, default `DATABASE_URL`) returns `500`. The server log confirms the precise cause: `psycopg.OperationalError: connection to server at "127.0.0.1", port 5432 failed: Connection refused` — the local PostgreSQL service is not provisioned in this environment. This is an infrastructure/environment limitation, not an application defect: routing, query construction, and serialization are all independently proven correct by the 17 passing automated tests, which exercise the exact same route handlers and schema through the SQLite fixture instead of a live PostgreSQL server. No persistent dataset currently exists behind this API in any real database.

## Warnings

Two pre-existing warnings, unrelated to this task (first observed in Task 1.2, still present):
```
StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
DeprecationWarning: The anyio.abc.BlockingPortal alias is deprecated, use anyio.from_thread.BlockingPortal instead.
```

## Exit Criteria

- All Task 4.1 tests passing: **17/17 — met.**
- Full regression suite passing: **156/156 — met.**
- `pip check` clean: **met.**
- `/health`, `/docs`, `/openapi.json` confirmed working: **met.**
- No secrets committed: **met** (scanned, none found).
- No new dependency added: **met** (`pyproject.toml` unchanged).

## Approval Gate

Task 4.1 is **APPROVED**. Per `CLAUDE.md`, Phase 5 (the `AssetInventoryTool`) requires its own explicit approval before work begins — it has not started.
