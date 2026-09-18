# Phase 5 — Asset Inventory Tool

_Phase 5 Status: **COMPLETE**_
_Task 5.1 Status: **APPROVED PENDING REVIEW** (implemented and tested in this session)_

## Purpose

Phase 5 (Asset Inventory Tool) is defined in `INFRARENEW_AI_CLAUDE_CODE_TASKS.md` under "# Phase 5 — Asset Inventory Tool":

- **Task 5.1.** Implement deterministic CrewAI tool `AssetInventoryTool`: `find_asset()`, `search_assets()`, `get_asset_details()`, `get_assets_by_vendor()`, `get_assets_by_type()`. Do not use the LLM for database filtering. Add unit tests.

This is now implemented — see `backend/app/tools/asset_inventory_tool.py` and `backend/tests/test_asset_inventory_tool.py`.

## What Was Implemented

`AssetInventoryTool`, a genuine `crewai.tools.BaseTool` subclass (confirmed via `issubclass(AssetInventoryTool, BaseTool)`, tested), exposing all five required capabilities as real, directly-callable Python methods, plus a working `_run()` CrewAI invocation entrypoint that dispatches to them based on a structured `operation` field.

## Why It Was Implemented This Way

A single CrewAI `BaseTool` most literally matches the master file's phrasing — "a CrewAI tool: AssetInventoryTool" (singular) with five "Capabilities" listed as methods, rather than five separate CrewAI tools. `BaseTool.args_schema` provides the natural place for a discriminated `operation` field plus per-operation parameters, so one tool genuinely offers five capabilities to an agent while still being fully typed and validated.

## Architecture (as built)

```
Future CrewAI Agent (Phase 6 — not yet built)
        ↓
AssetInventoryTool._run(**kwargs)          — backend/app/tools/asset_inventory_tool.py
        ↓
self._session_factory()                    — defaults to app.db.session.SessionLocal
        ↓
Five capability methods (find_asset, search_assets, get_asset_details,
get_assets_by_vendor, get_assets_by_type) — direct SQLAlchemy queries
        ↓
Asset ORM (app.db.models.asset.Asset)       — unchanged
        ↓
PostgreSQL (production) / SQLite (tests)
```

Confirmed **not** to depend on the Phase 4 FastAPI API: `test_tool_module_does_not_import_fastapi_or_httpx` inspects the module's actual `import`/`from` lines and asserts none reference `fastapi`, `httpx`, or `requests`.

## Actual Files Created

- `backend/app/tools/__init__.py`
- `backend/app/tools/asset_inventory_tool.py`
- `backend/tests/test_asset_inventory_tool.py`

## Actual Files Modified

- `backend/pyproject.toml` — added `crewai` to `dependencies`.

No other file was changed. `backend/app/api/assets.py` and `backend/app/schemas/asset.py` are untouched.

## Design Decisions Resolved During Implementation

- **CrewAI version:** `crewai==1.15.22` (the version `pip install crewai` resolved to at implementation time; no version was specified by the master file or prior planning docs, so none was invented in advance).
- **`find_asset()` vs. `get_asset_details()`:** kept as two distinct methods/operations, both performing the same underlying by-ID lookup today (the `Asset` schema has no separate "summary" vs. "full detail" representation to differentiate them further). This is documented in the module's own docstring as an explicit design decision, not a master-file distinction.
- **`search_assets()` filters:** explicit, typed, structured parameters — `name` (case-insensitive substring match), `category`, `vendor`, `environment` (all exact match) — AND-combined. No free-form/natural-language query field exists (verified by `test_search_assets_is_not_free_text_interpreted`).
- **`get_assets_by_type()` invalid category:** mirrors Phase 4's API — an unrecognized category string returns an empty list, not an error (`test_get_assets_by_type_invalid_category_returns_empty_list_not_error`).
- **Session handling:** the Tool holds a `session_factory` callable (defaulting to `SessionLocal`), not a live `Session` instance, as a Pydantic `PrivateAttr`. `_run()` opens and closes one session per invocation — mirroring `get_db()`'s per-request lifecycle without depending on FastAPI. Tests inject a factory returning the shared test session.
- **Output shape:** each method returns a plain `dict` (via `AssetRead.model_validate(...).model_dump(mode="json")`), and `_run()` wraps results in a small structured envelope (`{"found": bool, "asset": ...}` for single lookups, `{"count": int, "assets": [...]}` for list results) — JSON-serializable, no LLM-authored text.

## Deterministic Tool Principle — Verified

No LLM call exists anywhere in `asset_inventory_tool.py` (confirmed by inspection — the module imports only `pydantic`, `sqlalchemy`, `app.db.*`, `app.schemas.asset`, and `crewai.tools.BaseTool`; no `openai`/LLM client import). `test_repeated_calls_are_deterministic` and `test_repeated_search_calls_are_deterministically_ordered` confirm identical input against identical database state produces identical output across repeated calls.

## Error Handling — as Implemented

| Case | Actual behavior | Test |
|---|---|---|
| Invalid UUID | `_run()` returns `{"error": "..."}` | `test_find_asset_via_run_invalid_uuid_returns_controlled_error` |
| Asset not found | Method returns `None`; `_run()` returns `{"found": False, "asset": None}` | `test_find_asset_nonexistent_returns_none`, `test_find_asset_via_run_reports_not_found` |
| Vendor no matches | `[]` | `test_get_assets_by_vendor_no_match_returns_empty_list` |
| Type no matches (incl. unrecognized category) | `[]` | `test_get_assets_by_type_no_match_returns_empty_list`, `test_get_assets_by_type_invalid_category_returns_empty_list_not_error` |
| Search no matches | `[]` | `test_search_assets_no_match_returns_empty_list` |
| Missing required field for an operation | `_run()` returns `{"error": "..."}` | `test_run_missing_required_field_returns_controlled_error` |
| Unexpected exception inside a capability | `_run()` catches it and returns `{"error": "..."}` with no fabricated data alongside it | `test_run_unexpected_exception_is_controlled_not_fabricated` (simulated via monkeypatching a capability to raise `RuntimeError`) |

## Security — Reviewed for This Phase's Actual Scope

- All queries go through the SQLAlchemy ORM (`db.query(Asset)...`, `db.get(Asset, ...)`) — no raw SQL string-building anywhere in the module.
- No authentication/authorization introduced (none exists in the repository yet; not required by Task 5.1).
- No LLM call, hence no prompt-injection surface inside the Tool itself.
- No external command execution.
- Confirmed no HTTP client (`httpx`/`requests`) import — the Tool cannot reach out over the network at all.

## What an Agentic AI Tool Is (learning notes, unchanged from the design-finalization pass, now grounded in real code)

A Tool is a plain, deterministic function/class an LLM-driven Agent calls; the Agent decides *when* and *with what arguments*, the Tool does the actual work and returns real data or a clear "not found"/"no match" — never a fabricated answer. `AssetInventoryTool._run()` is exactly this: its `args_schema` is the contract an Agent (once Phase 6 exists) would populate, and its dispatch logic is 100% deterministic Python, never an LLM call.

## Tool vs. API (unchanged, now verified against real code in both phases)

Phase 4's `backend/app/api/assets.py` and Phase 5's `backend/app/tools/asset_inventory_tool.py` are two independent, side-by-side consumers of the same `Asset` ORM model — confirmed structurally distinct: neither file imports the other, and the Tool's test suite explicitly verifies no FastAPI/HTTP dependency exists.

## Agent/Tool Boundary — Why Business Reasoning Belongs to the Agent, Not the Tool

Unchanged from the design pass: the Tool's job ends at "here is the data matching these exact criteria, or a clear signal nothing matches." Nothing in `asset_inventory_tool.py` makes a judgment call about *which* result is "the right one," interprets a utilization figure, or otherwise reasons — that remains Phase 6's job.

## How Phase 5 Prepares for Phase 6

Phase 6's Asset Inventory Agent can now attach a real `AssetInventoryTool()` instance to its `tools=[...]` list. Phase 5 deliberately does not construct any `crewai.Agent` or `crewai.Task` object — those are Phase 6's scope.

## Scope

Exactly Task 5.1, as implemented: the `AssetInventoryTool` with its five capabilities, direct SQLAlchemy access, deterministic filtering, and 26 unit tests.

## Out of Scope (confirmed not implemented in this phase)

- The Asset Inventory Agent (Phase 6) — no `crewai.Agent`/`crewai.Task` object exists anywhere in the repository yet.
- Any other domain Tool (contract/capacity/vendor).
- The Crew (Phase 16), the Flow (Phase 17).
- Any change to the Phase 4 FastAPI Asset API.
- RAG/ChromaDB, authentication/RBAC, frontend changes, database migrations.

## Dependencies

Phase 2 (`Asset` ORM model, session foundation) and Phase 4 (approved, commit `3484d3d`) — both satisfied. CrewAI — now installed (`crewai==1.15.22`).

## Known Limitations

The Tool has been tested extensively as a standalone Python/CrewAI-`BaseTool` component (26 tests, all passing, using a real SQLite-backed database, never mocked query results). It has **not** been tested inside an actual running CrewAI `Agent`/`Crew`/`kickoff()` loop with a live LLM, because no Agent exists yet (that is Phase 6's scope) and no LLM API key is configured in this environment. This is a scope boundary, not a defect — Task 5.1 only requires the Tool and its own unit tests.

## Future Considerations

Phase 6 will construct the Asset Inventory Agent and attach this Tool to it, then (subject to LLM API access) exercise it through an actual agent reasoning loop for the first time.
