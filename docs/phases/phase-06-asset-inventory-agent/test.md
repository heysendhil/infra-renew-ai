# Phase 6 — Asset Inventory Agent

_Status: **COMPLETE (with a documented LLM-execution limitation)**_

## Testing Objective

Verify the Asset Inventory Agent and Task are correctly constructed and wired to the Phase 5 Tool, and that Task 6.2's ≥10 deterministic evaluation scenarios all produce correct, non-fabricated results. **Achieved, with the LLM-execution caveat below.**

## Test Strategy

Automated pytest, no live LLM call anywhere in the suite (none configured in this environment — see `understanding.md`). Agent/Task construction tests need no database. Evaluation-scenario tests reuse the shared `db_session` fixture, exactly as Phase 5's tests do.

## Test Results

### Task 6.1 — Agent/Task construction tests
```
backend/.venv/bin/python -m pytest tests/test_asset_inventory_agent.py -v
14 passed
```

### Task 6.2 — Evaluation scenarios
```
backend/.venv/bin/python -m pytest tests/test_asset_agent_evaluation_scenarios.py -v
12 passed
```

### Full backend regression
```
backend/.venv/bin/python -m pytest -q
208 passed, 35 warnings in 4.51s
```
182 pre-existing (Phases 1–5) + 26 new — nothing broken.

## Test Coverage

**Task 6.1 (14 tests):** role/goal exact match, genuine `crewai.Agent`/`crewai.Task` type checks, backstory present, tool wiring (default + injected), task-agent binding, structured `output_pydantic`, description requires tool-based evidence language, construction without an API key, and the `AssetEvidence`/`AssetInventoryFindings` schema shapes themselves.

**Task 6.2 (12 scenarios, ≥10 required, all 5 categories covered):**

| Category (master file) | Scenarios |
|---|---|
| Exact asset | 1 (found), 2 (full details) |
| Vendor filtering | 3 (matches), 4 (no matches) |
| Type filtering | 5 (matches), 6 (no matches) |
| Expiry | 7 (evidence available), 8 (evidence unavailable → `None`, not invented) |
| Missing asset | 9 (valid but unknown UUID), 10 (malformed identifier → controlled error) |
| Multiple matches | 11 (structured multi-filter search), 12 (exact count, no cross-vendor leakage) |

## Negative Tests

Vendor/type/search no-match cases (empty result, not an error); missing asset by unknown and by malformed UUID; a monkeypatched unexpected-exception path (inherited from Phase 5's Tool tests, re-confirmed still correct here since the Agent depends on the same Tool).

## Security Tests

No new attack surface introduced — the Agent has no direct DB/network access of its own (confirmed by inspection: no `sqlalchemy`/`httpx`/`requests` import in `asset_inventory_agent.py`).

## Data/AI Evaluation — Partial, With an Explicit Gap

This is the one area where "Data/AI Evaluation" cannot be marked simply "done": Task 6.2 nominally evaluates *Agent* behavior, but what was actually executed evaluates the *Tool* layer the Agent depends on (see `understanding.md`'s Known Limitation). No `crew.kickoff()` was run; no LLM-generated citation was inspected for accuracy. This is recorded here explicitly rather than silently treated as equivalent to full agent evaluation.

## Regression Tests

Full suite re-run and confirmed passing: **208 passed**. Phases 1–5 entirely unaffected.

## Manual Regression Checks

- `GET /health` → `200`
- `GET /docs` → `200`

## Warnings

The same 2 pre-existing warnings (Starlette/httpx, anyio) plus 33 new `DeprecationWarning`s emitted from inside the installed `crewai` package itself (`function_calling_llm`, `allow_code_execution`, `reasoning`/`planning_config` — all internal CrewAI library code, not this project's code; visible only when `Agent`/`Task` objects are constructed). No warning originates from `backend/app/agents/` or `backend/app/tools/`.

## Exit Criteria

- Task 6.1/6.2 tests passing: **26/26 — met.**
- Full regression suite passing: **208/208 — met.**
- `pip check` clean: **met.**
- `/health`, `/docs` confirmed working: **met.**
- No secrets committed: **met.**
- **Explicitly not met:** live-LLM verification of citation behavior — no API key available in this environment.

## Approval Gate

Phase 6 is implemented and tested to the full extent possible without a live LLM. Per `CLAUDE.md`, Phase 7 requires its own approval before beginning — proceeding sequentially per this session's authorized multi-phase execution, with this limitation carried forward transparently into that phase's own Agent work.
