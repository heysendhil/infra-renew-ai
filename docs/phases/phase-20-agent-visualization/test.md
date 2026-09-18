# Phase 20 — Agent Visualization

_Status: **COMPLETE (backend genuinely live-tested; frontend verified via build/type-check/lint, an ad-hoc Node smoke test, and live server-rendered-HTML inspection against a real running backend)**_

## Testing Objective

Verify the Execution Pipeline visualization derives every Flow/Crew/Agent/Tool/Evidence status from real backend fields (never a fake or simulated execution result); verify the two new `InfraRenewFlow` fields are exposed correctly; verify the frontend compiles, type-checks, and lints cleanly; verify a real completed investigation renders a genuinely varying, data-driven set of statuses. **Achieved, with the same frontend-testing-method caveat already documented in Phase 19 (no browser tool in this environment).**

## Test Strategy

**Backend**: automated pytest, same `db_session`/`RAGTool` pattern as Phase 17. **Frontend logic**: no JavaScript unit-test framework is authorized by `CLAUDE.md`'s Technology boundaries (Pytest is V1, Playwright is V1.5, nothing else named), so `lib/pipeline.ts`'s pure `computePipelineStages()` function was verified via an uncommitted, ad-hoc `node --experimental-strip-types` script exercising representative real scenarios directly. **Frontend integration**: `tsc --noEmit`, `npm run lint`, `npm run build`, plus a live smoke test against a temporary FastAPI backend seeded with real synthetic data and a real completed investigation, viewed through the repository's own already-running Next.js dev server.

## Test Results

### Backend
```
backend/.venv/bin/python -m pytest tests/test_infra_renew_flow.py -q
11 passed in 7.77s
```

### Full backend regression
```
backend/.venv/bin/python -m pytest -q
661 passed, 2293 warnings in 171.88s
```
Same count as Phase 19 (661) — this phase strengthens one existing test rather than adding a new test file, and adds no new backend endpoint.

### Frontend
```
npx tsc --noEmit
(no output - zero errors)

npm run lint
(no output - zero errors)

npm run build
✓ Compiled successfully
✓ Generating static pages (5/5)
Route (app): /, /_not-found, /assets/[assetId], /investigations/[jobId], /renewals
```

### Ad-hoc pure-logic smoke test (Node, uncommitted)
```
total stages: 23 (1 flow + 1 crew + 10 agents + 10 tools + 1 evidence)
flow: completed
crew: failed
agent[0] (Asset Inventory Agent): failed
agent[1] (Contract Intelligence Agent): pending
evidence: completed
stopped-early crew status: pending
pending investigation flow/crew status: pending / pending
```
All results matched the expected, hand-derived values for each of the three materially distinct real scenarios this environment can produce.

## Test Coverage

**Backend (`test_infra_renew_flow.py`, existing Crew/LLM-failure test strengthened):** confirms `crew_built=True` and `crew_kicked_off=False` are present and correct in the real result dict, alongside the pre-existing `crew_execution_failed=True`/`crew_error` assertions (unchanged from Phase 17).

**Frontend pure logic (ad-hoc, 3 scenarios):**
1. Real Crew failure after being built — `crew_built=True, crew_kicked_off=False, crew_execution_failed=True` → Crew "Failed", Agent 1 "Failed", Agents 2-10 "Pending", Evidence "Completed" (the deterministic fallback genuinely produced a recommendation).
2. Flow stopped before the Crew was ever built (`stopped_at` set, `crew_built=False`) → Crew "Pending" (never attempted).
3. Investigation still `pending` (no result yet) → Flow and Crew both "Pending".

**Frontend live/integration (manual, against a real running system):**
1. Seeded a fresh SQLite database with real Phase 3 synthetic data and started a temporary FastAPI backend.
2. Ran a real investigation to completion via direct API calls, confirming the response now includes `crew_built: true, crew_kicked_off: false, crew_execution_failed: true`.
3. Fetched `/investigations/{real-job-id}` from the repository's own already-running Next.js dev server (never started or killed by this session) and confirmed the "Execution Pipeline" heading, all 10 real Agent names, and all 10 real paired Tool names are present in the rendered output.
4. Counted status-label occurrences in the rendered payload: **9 "Completed", 2 "Failed", 12 "Pending"** — a genuinely non-uniform, data-driven distribution (Flow + Evidence + 7 evidence-available Tools = 9 Completed; Crew + Agent 1 = 2 Failed; Agents 2-10 + 3 evidence-unavailable Tools = 12 Pending), confirming the visualization reflects this specific investigation's real state rather than a static or fabricated display.

## Negative Tests

A Flow that stopped before building the Crew correctly shows Crew "Pending", not "Failed" (it was never attempted, which is a materially different, more accurate state). An investigation still in progress correctly shows "Pending" throughout rather than guessing a later state.

## Security Tests

`git status` reviewed clean before commit (backend and frontend). All new/modified files scanned for API-key/password/secret/private-key patterns — only the same pre-existing, benign `OPENAI_API_KEY` name/error-message references already present since Phase 17. This phase adds no new I/O, no new endpoint, and no new external dependency.

## Data/AI Evaluation — Makes Phase 17's Finding Visible, Not New

This phase does not introduce a new LLM-execution gap. It exposes, for the first time in the UI, the same real Crew/LLM failure Phase 17 first caught and Phase 18/19 already relied on for every completed investigation in this environment - now with an honest, clearly-labeled visual explanation directly on the page, rather than only in the raw JSON/API response.

## Regression Tests

Full backend suite re-run and confirmed passing: **661 passed**. Phases 1-19 entirely unaffected (the two new fields are additive; no existing consumer of the result dict asserts an exact key set).

## Manual Regression Checks

- Backend: real investigation lifecycle re-confirmed end to end on a live server, including the two new fields.
- Frontend: `tsc --noEmit`, `npm run lint`, `npm run build` all clean; live server-rendered HTML confirmed for the new Execution Pipeline section.

## Warnings

Same pre-existing CrewAI deprecation warnings as Phases 6-19 (2293 total across the full backend suite, all from the `crewai`/`litellm` libraries' own code).

## Exit Criteria

- Backend Phase 20 test passing: **11/11 in the affected file — met.**
- Full backend regression suite passing: **661/661 — met.**
- `pip check` clean: **met.**
- Frontend `tsc`/`lint`/`build` clean: **met.**
- Pure logic verified via ad-hoc Node script covering all 3 real scenarios: **met.**
- Live server-rendered-HTML verification against a real completed investigation, with a genuinely varying status distribution: **met.**
- No secrets committed: **met.**
- **Explicitly not met (same as Phase 19):** interactive browser/visual verification (no browser tool available in this environment).

## Approval Gate

Phase 20 is implemented and tested to the full extent genuinely possible in this environment. Every status the visualization shows is a real fact or a real, CrewAI-execution-order-grounded inference from `InfraRenewFlow`'s actual state - never a fabricated or simulated result. This is the final phase of this session's authorized Phase 11-20 execution. The required consolidated final evaluation (`docs/PHASE_11_TO_20_FINAL_EVALUATION.md`) follows next. Phase 21 is explicitly not started and requires its own separate approval.
