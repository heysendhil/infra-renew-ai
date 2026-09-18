# Phase 14 — Renewal Recommendation Agent

_Status: **COMPLETE (structural + genuinely live-tested evidence combination; the Agent's recommendation narrative has the same LLM-execution limitation as Phases 6-13)**_

## Testing Objective

Verify `RenewalRecommendationTool` correctly combines all 7 named evidence categories into the 10 named recommendation fields, never fabricates a value, and enforces `human_approval_required` as a hard, unbypassable invariant; verify the Renewal Recommendation Specialist Agent's construction/wiring. **Achieved, with the Agent-reasoning LLM-execution caveat below.**

## Test Strategy

Automated pytest. DB-backed factors use the shared `db_session` fixture. RAG/policy evidence uses a real `chromadb.EphemeralClient()` populated from the actual `knowledge/` documents - genuine retrieval, same as Phases 11-12. `RiskAssessmentTool` and `CostOptimizationTool` are reused unmodified from Phases 12/13. Agent construction tests follow the same no-LLM-API-key pattern as Phases 6-13.

## Test Results

```
backend/.venv/bin/python -m pytest tests/test_renewal_recommendation_tool.py \
  tests/test_renewal_recommendation_agent.py tests/test_recommendation_evaluation_scenarios.py -q
31 passed in 29.63s
```

### Full backend regression
```
backend/.venv/bin/python -m pytest -q
543 passed, 200 warnings in 84.03s
```
512 pre-existing (Phases 1-13) + 31 new — nothing broken.

## Test Coverage

**Task 14.1 — RenewalRecommendationTool (15 tests, mixed real-DB + real-ChromaDB):** missing asset returns `None`, all 10 named fields present, `human_approval_required` always `True`, `recommended_next_action` never invented by the Tool, current-state reflects real asset/capacity data, contract-state reflects a real contract / correctly reports unavailable when missing, risk field genuinely reuses `RiskAssessmentTool`'s factors, cost-analysis field genuinely reuses `CostOptimizationTool`'s options, evidence field aggregates missing-evidence and conflict signals, assumptions field aggregates cost-option assumptions, `_run()` dispatch and controlled errors (invalid UUID, missing asset), deterministic repeated recommendation.

**Task 14.1 (Agent) — construction/wiring (10 tests):** role/goal exact match, role consistency with `docs/agents.md`'s pre-existing catalog entry, tool wiring to a real `RenewalRecommendationTool`, task-agent binding + structured `RenewalRecommendation` output, task description forbids treating output as authorized, convenience-function construction, construction without an LLM API key, recommendation defaults to no fabricated recommendation, **`human_approval_required` cannot be set `False`** (a `pydantic.ValidationError` is raised, confirming the hard invariant holds even at the schema level), agent accepts an injected tool.

**Task 14.2 — Recommendation evaluation (6 tests, all 6 named scenarios):**
1. Strong evidence — full asset/contract/capacity/cost data present, every relevant field reports available.
2. Weak evidence — no contract, no capacity data, both correctly reported unavailable.
3. Missing evidence — no contract and no cost assumptions, all dependent cost options correctly reported unavailable with stated reasons.
4. Conflicting evidence — the real conflicting renewal-notice documents surface through the reused Risk factor, correctly flagged.
5. High-risk asset — production + EOL + 95% utilized + 10-days-to-expiry, every risk factor correctly flags high risk; `human_approval_required` still `True`.
6. Low-risk asset — non-production + active + 10% utilized + far from expiry, every risk factor correctly flags low risk; `human_approval_required` still `True` (the invariant holds regardless of risk level).

## Negative Tests

Missing asset (both `build_recommendation()` and `_run()`), invalid asset UUID, missing contract/capacity/cost-assumption evidence (all explicitly reported unavailable, never fabricated), attempted construction of `RenewalRecommendation` with `human_approval_required=False` (rejected by Pydantic validation).

## Security Tests

`git status` reviewed clean before commit. New source/test files scanned for API-key/password/secret/private-key patterns — none found. No HTTP calls, no raw SQL, no `eval`/`exec` — all database access delegated to already-security-reviewed Tools (Phases 5, 7, 9, 10); Risk/Cost evidence reuses Phases 12/13's already-security-reviewed composition.

## Data/AI Evaluation — Consistent With Phases 11-13's Finding

Like Phases 11-13 (and unlike Phases 6-10), the deterministic evidence-combination logic required no LLM and was genuinely, live tested end to end, including real ChromaDB retrieval and real cost arithmetic via the reused Tools. Only the Agent's actual `recommended_next_action` narrative synthesis (`crew.kickoff()`) remains untested, for the same reason as every prior Agent-bearing phase: no LLM API key is configured in this environment.

## Regression Tests

Full suite re-run and confirmed passing: **543 passed**. Phases 1-13 entirely unaffected (`/health`, `/docs`, `/openapi.json` all still return 200).

## Manual Regression Checks

- `GET /health` → `200`
- `GET /docs` → `200`
- `GET /openapi.json` → `200`
- `pip check` → clean

## Warnings

Same pre-existing CrewAI deprecation warnings as Phases 6-13 (200 total across the full suite, all from the `crewai` library's own code, none from this project's code). The same intermittent, non-blocking native teardown message noted in Phase 12's `test.md` (`libc++abi: ... recursive_mutex lock failed`) was observed once again after the full regression suite's results were already reported — confirmed not to affect pytest's exit code (`0`) and unrelated to test correctness.

## Exit Criteria

- Phase 14 tests passing: **31/31 — met.**
- Full regression suite passing: **543/543 — met.**
- `pip check` clean: **met.**
- `/health`, `/docs`, `/openapi.json` confirmed working: **met.**
- No secrets committed: **met.**
- Task 14.2's 6 named scenarios each have a dedicated, genuinely-tested case: **met.**
- **Explicitly not met:** live-LLM verification of the Agent's `recommended_next_action` narrative.

## Approval Gate

Phase 14 is implemented and tested to the full extent possible. Its evidence-combination logic required no LLM at all and was genuinely live-verified, consistent with Phases 11-13's finding, and `human_approval_required` is enforced as a hard, code-level invariant that a future live LLM cannot bypass. The Agent's actual recommendation narrative remains structurally-verified-only, honestly reported per this session's LIVE LLM RULE. Proceeding to Phase 15 next, per this session's explicit instruction not to pause between phases.
