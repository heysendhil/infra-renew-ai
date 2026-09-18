# Phase 14 — Renewal Recommendation Agent

_Status: **COMPLETE (structural + genuinely live-tested evidence combination; the Agent's recommendation narrative has the same LLM-execution limitation as Phases 6-13)**_

## Purpose

Phase 14 is defined in `INFRARENEW_AI_CLAUDE_CODE_TASKS.md`:

- **Task 14.1.** Combine Asset, Contract, Capacity, Vendor, RAG, Risk, Cost. Generate structured recommendation containing: Asset, Current State, Contract State, Risk, Evidence, Options, Cost Analysis, Assumptions, Recommended Next Action, Human Approval Required. Do not present an AI recommendation as an automatically authorized business decision.
- **Task 14.2 — Recommendation evaluation.** Test strong evidence, weak evidence, missing evidence, conflicting evidence, high-risk and low-risk assets.

Both implemented.

## Design Decision — Compose Phase 12's and Phase 13's Tools Wholesale

`RenewalRecommendationTool` reuses `RiskAssessmentTool` (Phase 12) and `CostOptimizationTool` (Phase 13) **directly, unmodified**, for the "Risk" and "Cost" inputs, rather than recomputing that logic. It adds its own Capacity and Vendor lookups (via `CapacityTool`/`VendorTool`, Phases 9/10) and assembles everything into the exact 10-field structure Task 14.1 names: `asset`, `current_state`, `contract_state`, `risk`, `evidence`, `options`, `cost_analysis`, `assumptions`, `recommended_next_action`, `human_approval_required`. This is the natural conclusion of the composition pattern started in Phase 12 and continued in Phase 13 - each phase's Tool becomes a reusable building block for the next.

## A Hard, Code-Enforced Invariant — `human_approval_required` Is Always `True`

**This is the most important fact about this phase.** Task 14.1 explicitly states: "Do not present an AI recommendation as an automatically authorized business decision." Rather than rely on Agent-level instruction alone (which an LLM could, in principle, fail to follow), this is enforced at two levels:

1. **`RenewalRecommendationTool.build_recommendation()`** always sets `human_approval_required=True` in its returned dict - there is no code path that sets it to `False`.
2. **`RenewalRecommendation`'s Pydantic schema** types the field as `Literal[True]` - constructing the schema with `human_approval_required=False` raises a `ValidationError` (tested directly). Even a future Agent's structured output literally cannot represent an auto-approved recommendation.

`recommended_next_action` is left `None` at the Tool layer for the same reason `RiskAssessmentTool`'s `overall_risk_level` and `CostOptimizationTool`'s `selected_option` were left for the Agent: the Tool never invents a narrative recommendation - only genuine LLM reasoning over the assembled evidence may propose one (Task 14.1's actual, untested-without-an-LLM-API-key step).

## Architecture (as built)

```
crewai.Task (build_renewal_recommendation_task)
        ↓ agent=
crewai.Agent "Renewal Recommendation Specialist" (build_renewal_recommendation_agent)
        ↓ tools=[RenewalRecommendationTool]
        ↓ RenewalRecommendationTool.build_recommendation(asset_id)
        ├─ AssetInventoryTool.get_asset_details()   → asset, current_state
        ├─ ContractTool.search_contracts()           → contract_state
        ├─ CapacityTool.get_utilization()             → current_state
        ├─ VendorTool.get_vendor()                    → evidence (vendor_evidence_available)
        ├─ RiskAssessmentTool.assess_risk()  (Phase 12, reused wholesale) → risk
        └─ CostOptimizationTool.compare_options()  (Phase 13, reused wholesale) → cost_analysis, options
        ↓
{asset, current_state, contract_state, risk, evidence, options, cost_analysis,
 assumptions, recommended_next_action: null, human_approval_required: true}
```

## Consistency With Existing Architecture Documentation

`docs/agents.md`'s pre-existing Phase 14 catalog row already named this agent's role **"Renewal Recommendation Specialist"** and its goal (combine Asset/Contract/Capacity/Vendor/RAG/Risk/Cost outputs into one structured recommendation with the exact named fields, never present it as an authorized decision) — the implementation here uses that exact role and goal.

## Actual Files Created

- `backend/app/tools/renewal_recommendation_tool.py`
- `backend/app/agents/renewal_recommendation_agent.py`
- `backend/tests/test_renewal_recommendation_tool.py`
- `backend/tests/test_renewal_recommendation_agent.py`
- `backend/tests/test_recommendation_evaluation_scenarios.py`

No existing file was modified. No new database table or column was added.

## Known Limitation — Live LLM Agent Reasoning Was Not Tested

Same as Phases 6-13: no LLM API key is configured, `crew.kickoff()` was not run. Unlike a typical Agent-bearing phase, **every field `RenewalRecommendationTool` produces except `recommended_next_action` is fully deterministic and was genuinely, live tested** — including real ChromaDB retrieval (via the reused Phase 11/12 policy path) and real cost arithmetic (via the reused Phase 13 cost engine). Only the Agent's actual `recommended_next_action` narrative remains structurally-verified-only.

## Evaluation — What Was Actually Tested

`test_recommendation_evaluation_scenarios.py` implements Task 14.2's six named scenarios, all against `RenewalRecommendationTool` directly (deterministic, no LLM needed):

1. **Strong evidence** — full asset/contract/capacity/cost data present; every relevant field reports `evidence_available=True`.
2. **Weak evidence** — an asset with no contract and no capacity data; both are correctly, honestly reported unavailable, never fabricated.
3. **Missing evidence** — no contract at all and no caller-supplied cost assumptions; `renew_current`, `replace`, and `migration` are all correctly reported unavailable, each with its own stated reason (`replace` and `migration` require assumptions regardless of contract state; `renew_current` requires the contract itself).
4. **Conflicting evidence** — the deliberately-conflicting renewal-notice-period document pair (Phase 11) surfaces through the reused Risk factor, correctly flagged `conflicting_evidence_detected=True`.
5. **High-risk asset** — production + end-of-life + 95% utilized + 10-days-to-expiry: every risk factor correctly flags high risk, and `human_approval_required` is still `True` (never auto-approved even for a critical asset).
6. **Low-risk asset** — non-production + active + 10% utilized + far from expiry: every risk factor correctly flags low risk, and `human_approval_required` is still `True` (never auto-approved even for a low-risk asset — the invariant holds regardless of risk level).

`test_renewal_recommendation_tool.py` additionally covers: missing asset, all 10 named fields present, `human_approval_required` always `True`, `recommended_next_action` never invented by the Tool, current/contract state reflecting real data, Risk/Cost fields genuinely reusing Phases 12/13's Tools, evidence aggregation, assumption aggregation, `_run()` dispatch and controlled errors, determinism.

## Security — Reviewed for This Phase's Actual Scope

`git status` confirmed clean before commit. New source/test files scanned for API-key/password/secret/private-key patterns — none found (only the string `OPENAI_API_KEY` as an environment-variable name in a test). `RenewalRecommendationTool` performs no HTTP calls, no raw SQL, no `eval`/`exec`; all database access is ORM-only, delegated to already-security-reviewed Tools (Phases 5, 7, 9, 10, 12, 13).

## Scope

Exactly Tasks 14.1 and 14.2, as implemented.

## Out of Scope (confirmed not implemented in this phase)

Vendor Communication Agent (Phase 15) through Agent Visualization (Phase 20). No FastAPI route for renewal recommendations was added.

## Dependencies

Phases 1-13 (all complete and approved). Directly composes `AssetInventoryTool` (Phase 5), `ContractTool` (Phase 7), `CapacityTool` (Phase 9), `VendorTool` (Phase 10), `RAGTool` (Phase 11), `RiskAssessmentTool` (Phase 12), and `CostOptimizationTool` (Phase 13).

## Future Considerations

If a future phase adds a real LLM API key, `crew.kickoff()` for the Renewal Recommendation Specialist Agent should be run for the first time and its `recommended_next_action` output validated against `RenewalRecommendation` - including confirming `human_approval_required` cannot be bypassed even through live LLM output (the `Literal[True]` schema constraint should reject any attempt).
