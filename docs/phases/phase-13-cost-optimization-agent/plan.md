# Phase 13 — Cost Optimization Agent

_Status: **COMPLETE (structural + genuinely live-tested cost engine and comparison; the Agent's narrative reasoning has the same LLM-execution limitation as Phases 6-12)**_

## Phase Objective

Implement a deterministic cost engine and a Cost Optimization Agent that compares renew-current, renew+expansion, replace, and migration options, stating assumptions and calculations, never auto-selecting one. **Done.**

## Prerequisites

Phase 12 (Risk Assessment Agent) — commit `b10ea97`. Phases 5/7's `AssetInventoryTool`/`ContractTool` — composed directly, same pattern `RiskAssessmentTool` established.

## Tasks (as defined in the master file)

- **Task 13.1 — Cost engine.** Implemented: all 5 named functions as pure, deterministic math.
- **Task 13.2 — Cost Optimization Agent.** Implemented: `CostOptimizationTool` comparing all 4 named options; Cost Analyst Agent/Task with a structured `CostComparison` output; `selected_option` always `null`.
- **Task 13.3 — Cost evaluation.** Implemented: 10 tests covering all 5 named scenarios.

## Implementation Sequence (as executed)

1. Read the master file's Phase 13 tasks and the pre-existing `docs/agents.md` section already naming this agent's role ("Cost Analyst").
2. Confirmed no expansion/replacement/migration pricing data exists anywhere in the schema (`Contract.recurring_cost`/`currency` and `Asset.purchase_cost`/`annual_support_cost`/`currency` are the only real cost fields).
3. Built `cost_calculations.py`'s 5 pure functions, requiring the caller to supply figures the schema doesn't provide - same design pattern as Phase 9's `calculate_growth_rate`/`forecast_capacity`.
4. Built `CostOptimizationTool.compare_options()`, composing `AssetInventoryTool`/`ContractTool` for real data; `renew_current` fully real, the other three options honestly `evidence_available=False` until the caller supplies assumptions.
5. Ran a manual end-to-end smoke test (real SQLite DB) confirming the composition and hand-verifying the arithmetic.
6. Built the Cost Analyst Agent/Task, matching `docs/agents.md`'s pre-existing role/goal exactly.
7. Wrote 49 new tests across 4 files; ran them (49 passed).
8. Ran the full suite (512 passed: 463 pre-existing + 49 new).
9. Ran `pip check` (clean) and manual `/health`/`/docs`/`/openapi.json` checks (all 200 — Phase 13 makes no FastAPI change).
10. Verified `git status` clean of secrets before commit.
11. Updated all three Phase 13 documentation files.

## Files Created

- `backend/app/tools/cost_calculations.py`
- `backend/app/tools/cost_optimization_tool.py`
- `backend/app/agents/cost_optimization_agent.py`
- `backend/tests/test_cost_calculations.py`
- `backend/tests/test_cost_optimization_tool.py`
- `backend/tests/test_cost_optimization_agent.py`
- `backend/tests/test_cost_evaluation_scenarios.py`

## Files Modified

None. No database schema change. No Cost ORM entity created.

## Acceptance Criteria — Evaluated Against Actual Evidence

| # | Criterion | Result |
|---|---|---|
| 1 | All 5 Task 13.1 functions implemented, deterministic | **PASS** — pure math, hand-verified, 15 tests |
| 2 | All 4 Task 13.2 options compared | **PASS** — `renew_current`, `renew_plus_expansion`, `replace`, `migration`, all present in every result |
| 3 | Assumptions and calculations output | **PASS** — every option's result includes an `assumptions` list stating what was supplied/defaulted |
| 4 | No option automatically approved | **PASS** — `selected_option` is always `null`, tested |
| 5 | No cost data fabricated | **PASS** — `renew_plus_expansion`/`replace`/`migration` all honestly report `evidence_available=False` when required assumptions are not supplied |
| 6 | Cost Optimization Agent created | **STRUCTURALLY PASS, RUNTIME UNVERIFIED** — same caveat as Phases 6-12 |
| 7 | Agent role consistent with existing `docs/agents.md` | **PASS** — "Cost Analyst" matches exactly, tested |
| 8 | Evaluation covers all 5 named scenarios | **PASS** — arithmetic, missing cost, different currencies, multi-year contracts, expansion and migration cost |
| 9 | Full regression suite remains passing | **PASS** — 512/512 |
| 10 | No secrets committed | **PASS** — `git status` reviewed, content-scanned |

## Definition of Done

- BUILD → TEST → EVALUATE cycle completed. **Done.**
- Full backend test suite passing (512/512). **Done.**
- `pip check` clean. **Done.**
- FastAPI `/health`, `/docs`, `/openapi.json` regression confirmed. **Done.**
- No secrets committed. **Done.**
- **Not done, explicitly flagged:** live-LLM verification of the Cost Analyst Agent's narrative reasoning (`crew.kickoff()` not run).

## Out of Scope (confirmed not touched)

Renewal Recommendation Agent (Phase 14) through Agent Visualization (Phase 20). No FastAPI route added. No Cost ORM entity or pricing dataset added.

## Known Limitations

1. Live-LLM agent execution untested for the Agent's narrative synthesis (same as Phases 6-12). The cost engine and comparison logic itself are **not** subject to this limitation — fully deterministic, genuinely tested, hand-verified.
2. `renew_plus_expansion`, `replace`, and `migration` are permanently unable to compute without caller-supplied assumptions given the current schema - this is complete and correct given what pricing data exists, not a partial implementation awaiting completion without a broader pricing-dataset decision first.
3. `replace`'s support-cost percentage defaults to 18% (a stated, documented industry-typical assumption) only when not explicitly supplied - always reported in the `assumptions` list either way.

## Human Approval Points

Phase 13 is implemented and tested to the full extent possible without a live LLM API key. Per this session's LIVE LLM RULE, the Agent's actual narrative output has not been verified live, and this is reported honestly rather than fabricated — the phase is still marked complete because Task 13.1's cost engine and Task 13.2's four-option comparison are fully, genuinely implemented and deterministic (no LLM needed for the arithmetic itself), and Task 13.3's evaluation scenarios all pass against real, hand-verified calculations. Phase 14 requires its own separate evaluation and proceeds next per this session's explicit instruction not to pause between phases.

## Expected Deliverables — Delivered

`cost_calculations.py`, `CostOptimizationTool`, Cost Analyst Agent/Task, 49 passing tests.
