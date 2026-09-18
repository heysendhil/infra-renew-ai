# Phase 12 — Risk Assessment Agent

_Status: **COMPLETE (structural + genuinely live-tested factor combination; the Agent's overall-risk-level reasoning has the same LLM-execution limitation as Phases 6-11)**_

## Testing Objective

Verify `RiskAssessmentTool` correctly and deterministically combines all 8 named evidence categories, never fabricates a missing factor, and correctly surfaces conflicting policy evidence; verify the Risk Analyst Agent's construction/wiring. **Achieved, with the Agent-reasoning LLM-execution caveat below.**

## Test Strategy

Automated pytest. DB-backed factors use the shared `db_session` fixture (SQLite, FK-enforced). The Policy factor uses a real `chromadb.EphemeralClient()` populated from the actual `knowledge/` documents - genuine embeddings and retrieval, not mocked, same as Phase 11. Agent construction tests follow the same no-LLM-API-key pattern as Phases 6-11.

## Test Results

```
backend/.venv/bin/python -m pytest tests/test_risk_assessment_tool.py \
  tests/test_risk_assessment_agent.py tests/test_risk_evaluation_scenarios.py -q
33 passed in 33.68s
```

### Full backend regression
```
backend/.venv/bin/python -m pytest -q
463 passed, 152 warnings in 57.67s
```
430 pre-existing (Phases 1-11) + 33 new — nothing broken.

## Test Coverage

**Task 12.1 — RiskAssessmentTool (15 tests, mixed real-DB + real-ChromaDB):** missing asset returns `None`, all 8 risk factors present, `business_criticality` correctly derives from `Asset.environment` (no invented field), capacity factor flags high utilization / correctly reports unavailable when capacity data is null, contract + renewal-timing factors reflect a real contract, no-contract case reports both as unavailable, lifecycle factor reflects EOL status with no fabricated date, vendor-state factor aggregates lifecycle breakdown across a vendor's assets, policy factor surfaces the real conflicting renewal-notice documents / correctly reports unavailable against an empty knowledge base, `_run()` dispatch + missing-asset + invalid-UUID controlled errors, deterministic repeated assessment.

**Task 12.1 (Agent) — construction/wiring (10 tests):** role/goal exact match, role consistency with `docs/agents.md`'s pre-existing catalog entry, tool wiring to a real `RiskAssessmentTool`, task-agent binding + structured `RiskAssessment` output, task description addresses missing/conflicting evidence, convenience-function construction, construction without an LLM API key, `RiskAssessment` defaults to no fabricated evidence, `RiskFactorSummary` requires traceable fields, agent accepts an injected tool.

**Task 12.2 — Risk evaluation (8 tests, all 7 named scenarios):**
1. Critical asset — production + EOL + 92% utilized + 12-days-to-expiry, every factor correctly flags high risk.
2. Low-risk asset — non-production + active + 10% utilized + >120 days out, every factor correctly flags low risk.
3. Expiring contract — 19 days to expiry correctly lands in the `<30 days` window.
4. EOL asset — `is_end_of_life=True` real; `eol_date_evidence_available=False`, never fabricated.
5. High utilization — 95% correctly flags `is_high_utilization=True`.
6. Missing evidence — no capacity/contract data (2 factors unavailable) and an empty knowledge base (policy unavailable) - 2 tests.
7. Conflicting evidence — both conflicting renewal-notice documents retrieved together, `multiple_sources_conflict_possible=True`.

## Negative Tests

Missing asset (both `assess_risk()` and `_run()`), invalid asset UUID, missing capacity/contract/policy evidence (all explicitly reported unavailable, never fabricated).

## Security Tests

`git status` reviewed clean before commit. New source/test files scanned for API-key/password/secret/private-key patterns — none found. No HTTP calls, no raw SQL, no `eval`/`exec` - all database access delegated to already-security-reviewed Tools (Phases 5-10); Policy factor reuses Phase 11's already-security-reviewed ChromaDB retrieval path.

## Data/AI Evaluation — Consistent With Phase 11's Finding

Like Phase 11 (and unlike Phases 6-10), the deterministic combination logic itself required no LLM and was genuinely, live tested end to end - including a real semantic query for the Policy factor. Only the Risk Analyst Agent's actual synthesis into an `overall_risk_level` judgment (`crew.kickoff()`) remains untested, for the same reason as every prior Agent-bearing phase: no LLM API key is configured in this environment.

## Regression Tests

Full suite re-run and confirmed passing: **463 passed**. Phases 1-11 entirely unaffected (`/health`, `/docs`, `/openapi.json` all still return 200).

## Manual Regression Checks

- `GET /health` → `200`
- `GET /docs` → `200`
- `GET /openapi.json` → `200`
- `pip check` → clean

## Warnings

Same pre-existing CrewAI deprecation warnings as Phases 6-11 (152 total across the full suite, all from the `crewai` library's own code, none from this project's code). One intermittent, non-blocking native teardown message (`libc++abi: ... recursive_mutex lock failed`) was observed once, after test results were already reported, when running `test_risk_evaluation_scenarios.py` alone - a known class of ChromaDB/onnxruntime interpreter-shutdown race on macOS when multiple `EphemeralClient` instances are created in one process. It did not recur when the full Phase 12 suite or the full regression suite were run, never affected pytest's exit code (confirmed `0` in every run), and is unrelated to test correctness.

## Exit Criteria

- Phase 12 tests passing: **33/33 — met.**
- Full regression suite passing: **463/463 — met.**
- `pip check` clean: **met.**
- `/health`, `/docs`, `/openapi.json` confirmed working: **met.**
- No secrets committed: **met.**
- Task 12.2's 7 named scenarios each have a dedicated, genuinely-tested case: **met.**
- **Explicitly not met:** live-LLM verification of the Risk Analyst Agent's `overall_risk_level` reasoning.

## Approval Gate

Phase 12 is implemented and tested to the full extent possible. Its core evidence-combination logic required no LLM at all and was genuinely live-verified, consistent with Phase 11's finding. The Agent's actual risk-level reasoning remains structurally-verified-only, honestly reported per this session's LIVE LLM RULE. Proceeding to Phase 13 next, per this session's explicit instruction not to pause between phases.
