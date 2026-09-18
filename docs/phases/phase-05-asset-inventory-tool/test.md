# Phase 5 — Asset Inventory Tool

_Phase 5 Status: **COMPLETE**_

## Testing Objective

Verify that `AssetInventoryTool`'s five capabilities behave correctly and deterministically, that not-found/no-match cases are handled without fabricating data, that it is a genuine CrewAI tool with no FastAPI dependency, and that the existing backend regression suite is unaffected. **Achieved.**

## Test Strategy

Automated pytest, calling the Tool's methods directly as Python objects and through `_run()` (the CrewAI invocation path), reusing the shared `db_session` fixture from `backend/tests/conftest.py` — an in-memory, foreign-key-enforced SQLite database. No test touches a live PostgreSQL server or makes a real LLM call.

## Test Results

### Task 5.1 Tool tests
```
backend/.venv/bin/python -m pytest tests/test_asset_inventory_tool.py -v
26 passed
```

### Full backend regression
```
backend/.venv/bin/python -m pytest -q
182 passed, 2 warnings in 4.42s
```
156 pre-existing (Phases 1–4) + 26 new — nothing broken.

## Test Coverage

| Area | Test(s) |
|---|---|
| `find_asset()` — existing, nonexistent, via `_run()` (found/not-found/invalid UUID) | 5 tests |
| `get_asset_details()` — existing, nonexistent, distinctness from `find_asset()` | 3 tests |
| `get_assets_by_vendor()` — match, no-match, via `_run()` | 3 tests |
| `get_assets_by_type()` — match, no-match, invalid category (→ `[]` not error) | 3 tests |
| `search_assets()` — name substring, combined filters, no-match, no-filter (all), structured-only field check | 5 tests |
| Determinism — repeated identical calls, repeated ordering | 2 tests |
| Error handling — missing required field, invalid operation, unexpected exception (simulated via monkeypatch) | 3 tests |
| Structural — genuine `BaseTool` subclass, no FastAPI/httpx/requests import | 2 tests |

## Negative Tests

- Nonexistent asset UUID (both direct method call and `_run()`).
- Invalid/malformed UUID string via `_run()`.
- Vendor / type / search with zero matches.
- Missing required field for a given operation.
- Unrecognized `operation` value.
- Simulated unexpected exception inside a capability (confirms `_run()` returns a controlled `{"error": ...}` with no fabricated `"asset"` key alongside it).

## Deterministic Behavior — Tested

`test_repeated_calls_are_deterministic` and `test_repeated_search_calls_are_deterministically_ordered` directly assert identical results across repeated calls against identical database state.

## Mock/Fixture Strategy

Reused `backend/tests/conftest.py`'s `db_session` fixture unchanged. A new local `tool` fixture (in `test_asset_inventory_tool.py`) constructs `AssetInventoryTool(session_factory=lambda: db_session)`, injecting the shared test session in place of the real `SessionLocal` — no mocking of query results; every test runs against a real (test) database.

## Security Tests

No dedicated security test suite for this phase (none required by Task 5.1's actual scope). Verified as part of the structural tests: no raw SQL in the module, no HTTP client import, no LLM import.

## Data/AI Evaluation

Not applicable — the Tool has no LLM component of its own (confirmed by import inspection).

## Regression Tests

Full suite re-run and confirmed passing: **182 passed**. All prior phases' tests (Phase 1's `/health`, Phase 2's model tests, Phase 3's synthetic-data tests, Phase 4's Asset API tests) continue to pass unmodified.

## Manual Regression Checks

- `GET /health` → `200`
- `GET /docs` → `200`
- `GET /openapi.json` → `200`

Confirms Phase 4's FastAPI surface is entirely unaffected by the Phase 5 Tool addition.

## Issues Found and Fixed During Testing

Two test bugs were found and fixed while getting the new suite to green (both were test-authoring mistakes, not implementation defects):
1. A test accessed `AssetInventoryTool.args_schema` at the class level, which fails under Pydantic's model attribute resolution for this field; fixed to use an instance (`tool.args_schema`).
2. A test searched the whole module source (including comments/docstrings) for the substring `"fastapi"`, which incorrectly failed against the module's own docstring explaining that FastAPI is *not* used; fixed to only inspect actual `import`/`from` statement lines.

## Warnings

The same two pre-existing warnings from Task 1.2 (`StarletteDeprecationWarning` re: httpx, `anyio.abc.BlockingPortal` deprecation) — unrelated to this phase, unchanged.

## Exit Criteria

- All Task 5.1 tests passing: **26/26 — met.**
- Full regression suite passing: **182/182 — met.**
- `pip check` clean: **met.**
- `/health`, `/docs`, `/openapi.json` confirmed working: **met.**
- No secrets committed: **met** (scanned, none found).

## Approval Gate

Task 5.1 is implemented and tested. Per `CLAUDE.md`, Phase 6 requires its own explicit approval before beginning — proceeding sequentially per this session's authorized multi-phase execution.
