# Phase 14 — Renewal Recommendation Agent

_Status: **COMPLETE (structural + genuinely live-tested evidence combination; the Agent's recommendation narrative has the same LLM-execution limitation as Phases 6-13)**_

## Phase Objective

Combine Asset, Contract, Capacity, Vendor, RAG, Risk, and Cost evidence into one structured recommendation with the 10 named fields, never presenting it as an automatically authorized business decision. **Done.**

## Prerequisites

Phase 13 (Cost Optimization Agent) — commit `d2dbdcb`. Phases 5/7/9/10/11/12/13's Tools — composed directly, reusing `RiskAssessmentTool` and `CostOptimizationTool` wholesale.

## Tasks (as defined in the master file)

- **Task 14.1.** Implemented: `RenewalRecommendationTool` combining all 7 named evidence categories into the 10 named recommendation fields; Renewal Recommendation Specialist Agent/Task with a structured `RenewalRecommendation` output; `human_approval_required` enforced as a hard, code-level `Literal[True]` invariant.
- **Task 14.2 — Recommendation evaluation.** Implemented: 6 tests covering all 6 named scenarios.

## Implementation Sequence (as executed)

1. Read the master file's Phase 14 tasks and the pre-existing `docs/agents.md` section already naming this agent's role ("Renewal Recommendation Specialist") and its exact 10-field output structure.
2. Designed `RenewalRecommendationTool` to reuse `RiskAssessmentTool` (Phase 12) and `CostOptimizationTool` (Phase 13) wholesale for the "Risk" and "Cost" inputs, adding its own Capacity/Vendor lookups.
3. Decided, and implemented, `human_approval_required` as a hard invariant at two levels: the Tool always returns `True`; the Agent's `RenewalRecommendation` schema types it as `Literal[True]`, rejecting `False` at validation time.
4. Ran a manual end-to-end smoke test (real SQLite DB + real ChromaDB with the actual `knowledge/` documents) confirming the full composition works.
5. Built the Renewal Recommendation Specialist Agent/Task, matching `docs/agents.md`'s pre-existing role/goal exactly.
6. Wrote 31 new tests across 3 files; ran them (31 passed).
7. Ran the full suite (543 passed: 512 pre-existing + 31 new).
8. Ran `pip check` (clean) and manual `/health`/`/docs`/`/openapi.json` checks (all 200 — Phase 14 makes no FastAPI change).
9. Verified `git status` clean of secrets before commit.
10. Updated all three Phase 14 documentation files.

## Files Created

- `backend/app/tools/renewal_recommendation_tool.py`
- `backend/app/agents/renewal_recommendation_agent.py`
- `backend/tests/test_renewal_recommendation_tool.py`
- `backend/tests/test_renewal_recommendation_agent.py`
- `backend/tests/test_recommendation_evaluation_scenarios.py`

## Files Modified

None. No database schema change. `RiskAssessmentTool` and `CostOptimizationTool` (Phases 12/13) reused, unmodified.

## Acceptance Criteria — Evaluated Against Actual Evidence

| # | Criterion | Result |
|---|---|---|
| 1 | Combines all 7 named evidence categories | **PASS** — Asset, Contract, Capacity, Vendor, RAG, Risk, Cost, all tested |
| 2 | Structured recommendation contains all 10 named fields | **PASS** — `asset`, `current_state`, `contract_state`, `risk`, `evidence`, `options`, `cost_analysis`, `assumptions`, `recommended_next_action`, `human_approval_required`, tested |
| 3 | Never presents recommendation as automatically authorized | **PASS** — `human_approval_required` is a hard `Literal[True]` invariant, tested to reject `False` at validation time |
| 4 | No evidence invented | **PASS** — every field reuses already-tested, evidence-flagged Tool output; `recommended_next_action` left `None` at the Tool layer |
| 5 | Renewal Recommendation Specialist Agent created | **STRUCTURALLY PASS, RUNTIME UNVERIFIED** — same caveat as Phases 6-13 |
| 6 | Agent role consistent with existing `docs/agents.md` | **PASS** — "Renewal Recommendation Specialist" matches exactly, tested |
| 7 | Evaluation covers all 6 named scenarios | **PASS** — strong evidence, weak evidence, missing evidence, conflicting evidence, high-risk asset, low-risk asset |
| 8 | Full regression suite remains passing | **PASS** — 543/543 |
| 9 | No secrets committed | **PASS** — `git status` reviewed, content-scanned |

## Definition of Done

- BUILD → TEST → EVALUATE cycle completed. **Done.**
- Full backend test suite passing (543/543). **Done.**
- `pip check` clean. **Done.**
- FastAPI `/health`, `/docs`, `/openapi.json` regression confirmed. **Done.**
- No secrets committed. **Done.**
- **Not done, explicitly flagged:** live-LLM verification of the Agent's `recommended_next_action` narrative (`crew.kickoff()` not run).

## Out of Scope (confirmed not touched)

Vendor Communication Agent (Phase 15) through Agent Visualization (Phase 20). No FastAPI route added.

## Known Limitations

1. Live-LLM agent execution untested for the Agent's `recommended_next_action` synthesis (same as Phases 6-13). `RenewalRecommendationTool`'s evidence combination itself is **not** subject to this limitation — fully deterministic, genuinely tested end to end.
2. Inherits every documented limitation from the Tools it composes: no `business_criticality` field (Phase 12), no expansion/replacement/migration pricing data (Phase 13), no `eol_date`/upgrade-path data (Phase 10).

## Human Approval Points

Phase 14 is implemented and tested to the full extent possible without a live LLM API key. Per this session's LIVE LLM RULE, the Agent's actual `recommended_next_action` output has not been verified live, and this is reported honestly rather than fabricated — the phase is still marked complete because Task 14.1's "combine ... generate structured recommendation ... do not present as an authorized decision" requirement is fully, genuinely satisfied by `RenewalRecommendationTool` (deterministic, tested, `human_approval_required` enforced as a hard invariant, no LLM needed for the combination itself) and Task 14.2's evaluation scenarios all pass against it directly. Phase 15 requires its own separate evaluation and proceeds next per this session's explicit instruction not to pause between phases.

## Expected Deliverables — Delivered

`RenewalRecommendationTool`, Renewal Recommendation Specialist Agent/Task, 31 passing tests.
