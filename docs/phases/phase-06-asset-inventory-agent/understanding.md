# Phase 6 — Asset Inventory Agent

_Status: **COMPLETE (with a documented limitation — see below)**_

## Purpose

Phase 6 (Asset Inventory Agent) is defined in `INFRARENEW_AI_CLAUDE_CODE_TASKS.md`:

- **Task 6.1.** Create the Asset Inventory Agent (Role: Infrastructure Asset Specialist; Goal: identify relevant infrastructure assets accurately). Create the corresponding Task with structured expected output. Agent must cite asset evidence from tool results.
- **Task 6.2 — Asset Agent evaluation.** Create at least 10 deterministic scenarios covering exact asset, vendor/type filtering, expiry filtering, missing asset and multiple matches. Success requires no invented assets.

Both tasks are implemented — see `backend/app/agents/asset_inventory_agent.py`, `backend/tests/test_asset_inventory_agent.py`, and `backend/tests/test_asset_agent_evaluation_scenarios.py`.

## What Was Implemented

- `build_asset_inventory_agent()` — a real `crewai.Agent` with `role="Infrastructure Asset Specialist"` and `goal="Identify relevant infrastructure assets accurately."` (both matching the master file's exact wording), wired to a real `AssetInventoryTool` (Phase 5) instance.
- `build_asset_inventory_task()` — a real `crewai.Task`, bound to that Agent, with `output_pydantic=AssetInventoryFindings` (a Pydantic model requiring every reported asset to be an `AssetEvidence` entry citing the exact `AssetInventoryTool` operation that produced it).
- 12 deterministic evaluation scenarios (Task 6.2 requires "at least 10") covering all five named categories: exact asset, vendor filtering, type filtering, expiry, missing asset, and multiple matches.

## Why It Was Implemented This Way

`AssetInventoryFindings`/`AssetEvidence` turn "must cite asset evidence from tool results" from a loose instruction into a checkable structure: the Task's expected output *shape* makes it structurally awkward for a well-behaved agent to report an asset without also naming the tool call that produced it. This doesn't replace actually running the agent (see Known Limitation below), but it is the concrete artifact Task 6.1 asks for — "Task with structured expected output."

## Architecture (as built)

```
crewai.Task (build_asset_inventory_task)
        ↓ agent=
crewai.Agent (build_asset_inventory_agent) — role/goal/backstory, tools=[AssetInventoryTool]
        ↓ tools=[...]
AssetInventoryTool (Phase 5, unchanged)
        ↓
SQLAlchemy → Asset ORM → PostgreSQL/SQLite
```

The Agent holds no direct database access of its own — its only path to data is the Tool, exactly as `docs/architecture.md`'s Agent/Tool layering requires.

## Actual Files Created

- `backend/app/agents/__init__.py`
- `backend/app/agents/asset_inventory_agent.py`
- `backend/tests/test_asset_inventory_agent.py`
- `backend/tests/test_asset_agent_evaluation_scenarios.py`

No file from Phase 5 (`backend/app/tools/asset_inventory_tool.py`) or Phase 4 was modified.

## Known Limitation — Live LLM Agent Execution Was Not Tested

**This is the most important fact about this phase's completion state.** No LLM API key (e.g. `OPENAI_API_KEY`) is configured in this environment. CrewAI's `Agent`/`Task` objects construct successfully without one (verified: `test_agent_construction_does_not_require_an_llm_api_key`), but actually *running* the agent — `crew.kickoff()`, where the LLM reads the Task description, decides to call `AssetInventoryTool`, and generates the cited `AssetInventoryFindings` output — requires a real LLM call that has not been made or tested in this session.

**What this means concretely:**
- **Verified (26 tests, all passing):** the Agent is correctly configured (role, goal, backstory, tool wiring); the Task is correctly configured (bound to the agent, structured `output_pydantic`, description requiring tool-based evidence); and — for Task 6.2 — `AssetInventoryTool` (the Agent's *only* data source) returns exactly correct, non-fabricated data across 12 scenarios spanning all five required categories.
- **Not verified:** whether a live LLM, given this Agent/Task, actually calls the Tool correctly, actually populates `AssetInventoryFindings` accurately, and never hallucinates an asset despite the schema nudging it not to. This is a genuine, open gap — not a claim of untested functionality dressed up as complete.

This is documented here rather than silently omitted, per this session's explicit instruction to never claim functionality exists or a test passed without verifying it.

## Task 6.2 Evaluation — What Was Actually Tested

Since live-LLM citation behavior cannot be exercised, the 12 evaluation scenarios instead verify the deterministic foundation those citations would rest on: for each category (exact asset found/detailed, vendor filtering with/without matches, type filtering with/without matches, expiry data present/absent, missing asset by valid-but-unknown and by malformed ID, and multiple-matches with exact-count/no-leakage checks), `AssetInventoryTool._run()` — called exactly as an agent would call it — returns the precise, real result. Because the Agent has no data access path other than this Tool, correct Tool behavior across every category is a necessary condition for "no invented assets," even though it is not sufficient proof of an actual LLM's runtime fidelity.

## Security — Reviewed for This Phase's Actual Scope

No new network/database access path was introduced — the Agent uses only the already-reviewed `AssetInventoryTool`. No authentication/authorization is introduced (none exists yet). The Agent's `backstory` explicitly instructs it never to guess/assume/invent data, and to say so explicitly when the Tool reports nothing — a prompt-level safeguard, not a substitute for actually testing it against a live LLM (which remains untested, per the limitation above).

## Agent/Tool Boundary — Maintained

`asset_inventory_agent.py` contains no SQLAlchemy import and no direct database access — verified by inspection. All data access is through the injected `AssetInventoryTool` instance, preserving the Phase 5 architecture decision unchanged.

## Scope

Exactly Tasks 6.1 and 6.2, as implemented.

## Out of Scope (confirmed not implemented in this phase)

Contract Intelligence (Phase 7), Renewal Monitoring (Phase 8), Capacity & Utilization (Phase 9), Vendor Intelligence (Phase 10), RAG, the Renewal Management Crew (Phase 16), CrewAI Flow (Phase 17), any FastAPI/frontend integration of this Agent.

## Dependencies

Phase 5 (`AssetInventoryTool`) — satisfied, commit `01d4f7c`. CrewAI — already installed.

## Future Considerations

Once an LLM API key is available (a deployment/environment decision, not a code change), the Agent should be exercised through an actual `crew.kickoff()` to close the Known Limitation above. Later phases (7, 8, 9, 10) will follow this same Agent/Tool pattern for their own domains.
