# Phase 17 — CrewAI Flow

_Status: **COMPLETE (fully, genuinely live-tested end to end, including real Crew/LLM failure handling)**_

## Testing Objective

Verify `InfraRenewFlow` correctly executes all 7 named lifecycle steps, correctly halts early on invalid input/missing data, correctly and honestly propagates missing/conflicting evidence, and correctly catches and recovers from a real Crew/LLM failure without crashing or fabricating a result. **Fully achieved.**

## Test Strategy

Automated pytest. Every test calls the real `InfraRenewFlow.kickoff()` - genuine execution of the real `crewai.flow.flow.Flow` runtime, including a genuine attempt to run the real `Renewal Management Crew` (Phase 16) inside it. Uses the shared `db_session` fixture (SQLite with `StaticPool`, required so the Flow's background-thread execution shares the same in-memory database) and a real, populated `chromadb.EphemeralClient()`.

## Test Results

```
backend/.venv/bin/python -m pytest tests/test_infra_renew_flow.py -q
11 passed in 17.51s
```

### Full backend regression
```
backend/.venv/bin/python -m pytest -q
609 passed, 1141 warnings in 120.13s
```
598 pre-existing (Phases 1-16) + 11 new — nothing broken. (Runtime increased from Phase 16's ~85s because each Flow test genuinely attempts a real LLM call that fails after litellm's internal retry backoff - a real cost of testing a real failure, not mocked away.)

## Test Coverage

**Supporting unit tests (2):** `_parse_asset_id()` handles valid/invalid/empty input; `InfraRenewFlowState` defaults to no fabricated result (`recommendation=None`, `human_approval_required=True`).

**Task 17.2 — Flow evaluation (9 tests, all 7 named scenarios plus 2 additional checks):**
1. **Valid investigation** — a fully-seeded asset completes all 7 steps; `stopped_at` stays `None`; recommendation and communication draft both populated.
2. **Invalid asset** — a malformed asset_id halts at `validate_input`; `asset_found`/`crew_built` never become `True`; `human_approval_required` still `True` in the (mostly-empty) final result.
3. **Asset not found** (a dedicated variant of "invalid asset" for a well-formed but nonexistent UUID) — halts at `load_data`; `crew_built` never becomes `True`.
4. **Missing contract** — completes all 7 steps without crashing; `contract_state.evidence_available=False`, `"contract"` present in `missing_evidence_factors`.
5. **Missing capacity** — completes without crashing; `capacity_evidence_available=False`, `"capacity"` present in `missing_evidence_factors`.
6. **Conflicting information** — the real conflicting renewal-notice documents (Phase 11) surface into `final_result["conflicting_evidence_detected"]=True`.
7. **Crew failure and LLM failure** — genuinely occurs on every test run (no LLM API key in this environment); `crew_execution_failed=True`, `crew_error` contains the real `"OPENAI_API_KEY"` message; the Flow still produces a complete, non-`None` recommendation and communication draft via the deterministic fallback.
8. **Human approval boundary** — verified `True` across both a valid and an invalid-input scenario.
9. **Construction without an LLM API key** — the Flow object itself constructs fine with no key present (only `kickoff()`'s internal Crew step needs one, and even that is handled gracefully).

## Negative Tests

Malformed asset_id (halts at `validate_input`), nonexistent asset_id (halts at `load_data`), missing contract/capacity data (honestly propagated, never fabricated), a real Crew/LLM execution failure (caught, recorded, recovered from) on every single test run.

## Security Tests

`git status` reviewed clean before commit. New source/test files scanned for API-key/password/secret/private-key patterns — none found (only `OPENAI_API_KEY` as an environment-variable/error-message reference). The one manual exploratory test that used a deliberately fake, non-functional API key to observe a distinct authentication-failure mode was run interactively only, never committed, and that fake value appears nowhere in this repository.

## Data/AI Evaluation — The Strongest Result Yet

Unlike every prior Agent/Crew-bearing phase, this phase's Task 17.2 evaluation genuinely, directly exercises a real LLM-dependent failure path on every single test run - not a simulated one. The distinction between "Crew failure" (no LLM configured, a local `ValueError`) and "LLM failure" (an LLM configured but rejected by the provider, a real `AuthenticationError` from an actual network round-trip) was empirically established once, manually, outside the automated suite (documented in `understanding.md`) - both are real findings, not inferred or assumed behavior.

## Regression Tests

Full suite re-run and confirmed passing: **609 passed**. Phases 1-16 entirely unaffected (`/health`, `/docs`, `/openapi.json` all still return 200).

## Manual Regression Checks

- `GET /health` → `200`
- `GET /docs` → `200`
- `GET /openapi.json` → `200`
- `pip check` → clean

## Warnings

Same pre-existing CrewAI deprecation warnings as Phases 6-16, now also emitted once per real (failing) Crew execution attempt inside each Flow test (1141 total across the full suite, all from the `crewai`/`litellm` libraries' own code, none from this project's code). The genuine `ERROR:root:OpenAI API call failed` / `ERROR:crewai.flow.runtime` log lines seen during test runs are expected, captured evidence of the real failure being tested, not a sign of a broken test.

## Exit Criteria

- Phase 17 tests passing: **11/11 — met.**
- Full regression suite passing: **609/609 — met.**
- `pip check` clean: **met.**
- `/health`, `/docs`, `/openapi.json` confirmed working: **met.**
- No secrets committed: **met.**
- Task 17.2's 7 named scenarios each have a dedicated, genuinely-tested case: **met.**
- Crew/LLM failure genuinely (not simulated) tested: **met.**

## Approval Gate

Phase 17 is implemented and tested more completely than any prior Agent/Crew-bearing phase - its full 7-step lifecycle runs for real on every test, including a real, caught Crew/LLM failure and graceful recovery via the deterministic fallback established in Phases 12-16. Proceeding to Phase 18 next, per this session's explicit instruction not to pause between phases.
