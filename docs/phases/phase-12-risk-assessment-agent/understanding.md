# Phase 12 — Risk Assessment Agent

_Status: **COMPLETE (structural + genuinely live-tested factor combination; the Agent's overall-risk-level reasoning has the same LLM-execution limitation as Phases 6-11)**_

## Purpose

Phase 12 is defined in `INFRARENEW_AI_CLAUDE_CODE_TASKS.md`:

- **Task 12.1.** Combine Asset, Contract, Capacity, Lifecycle, Business Criticality, Renewal Timing, Vendor State and Policy into structured risk factors. Do not invent evidence.
- **Task 12.2 — Risk evaluation.** Test critical asset, low-risk asset, expiring contract, EOL asset, high utilization, missing evidence and conflicting evidence.

Both implemented.

## Design Decision — RiskAssessmentTool Composes the Existing Tools, Rather Than Re-Querying the Database

`docs/architecture.md`'s Data Flow already describes the Risk Assessment Agent's step as one that "combines 4-9" (the outputs of the Contract Intelligence, Renewal Monitoring, Capacity, Vendor Intelligence, and Knowledge/RAG agents). Rather than write new, duplicate database-access code, `RiskAssessmentTool` directly calls the already-tested plain methods of `AssetInventoryTool`, `ContractTool`, `CapacityTool`, `RenewalMonitoringTool`, `VendorTool`, and `RAGTool` (all of which expose plain, directly-callable methods taking a `Session` alongside their CrewAI `_run()` entrypoint - the same pattern established since Phase 5). This means `RiskAssessmentTool.assess_risk()` produces one consolidated, evidence-flagged payload for the eventual Risk Analyst Agent to reason over, instead of requiring the Agent to make six separate tool calls itself (that orchestration remains the Crew/Flow's job in Phases 16-17, not this phase's).

## A Real Dependency Gap, Handled Exactly as Instructed — No `business_criticality` Field

**This is the most important fact about this phase**, structurally identical to Phase 10's Vendor-model gap. There is no `business_criticality` field anywhere in the schema (Master Task 2.2 never added one). Per this session's Dependency Rule, `Asset.environment` (`production` / `non_production` / `staging` / `development` / `test` / `disaster_recovery`) is used as the real, honest proxy: "is this a production asset?" is a genuine, stored fact, not an invented criticality score. This is documented explicitly in the Tool's own module docstring and in `_business_criticality_factor()`'s output (`note` field), not silently substituted.

## Architecture (as built)

```
crewai.Task (build_risk_assessment_task)
        ↓ agent=
crewai.Agent "Risk Analyst" (build_risk_assessment_agent) — tools=[RiskAssessmentTool]
        ↓ RiskAssessmentTool.assess_risk(asset_id)
        ├─ AssetInventoryTool.get_asset_details()     → asset_context, business_criticality, lifecycle
        ├─ ContractTool.search_contracts()             → contract
        ├─ CapacityTool.get_utilization()               → capacity
        ├─ RenewalMonitoringTool.renewal_window()       → renewal_timing
        ├─ VendorTool.get_eol() / get_vendor_lifecycle() → lifecycle, vendor_state
        └─ RAGTool.search_knowledge()                    → policy
        ↓
{risk_factors: {...8 factors...}, missing_evidence_factors: [...]}
```

## Consistency With Existing Architecture Documentation

- `docs/agents.md`'s pre-existing Phase 12 catalog row already named this agent's role **"Risk Analyst"** and its goal (combine Asset/Contract/Capacity/Lifecycle/Business Criticality/Renewal Timing/Vendor State/Policy into structured risk factors, never invent evidence) — the implementation here uses that exact role and goal.
- `docs/data-architecture.md` already listed "Risk assessments — Structured risk factors produced by the Risk Assessment Agent — Phase 12" — matches exactly, no correction needed.

## Actual Files Created

- `backend/app/tools/risk_assessment_tool.py`
- `backend/app/agents/risk_assessment_agent.py`
- `backend/tests/test_risk_assessment_tool.py`
- `backend/tests/test_risk_assessment_agent.py`
- `backend/tests/test_risk_evaluation_scenarios.py`

No existing file was modified. No new database table or column was added; no `business_criticality` field was invented.

## Known Limitation — Live LLM Agent Reasoning Was Not Tested

Same as Phases 6-11: no LLM API key is configured, `crew.kickoff()` was not run. Unlike Task 11.4, **every risk factor RiskAssessmentTool produces is fully deterministic and was genuinely, live tested** (including the Policy factor, which performs a real ChromaDB semantic query, same as Phase 11). Only the Agent's synthesis of those factors into a single `overall_risk_level` judgment remains structurally-verified-only.

## Evaluation — What Was Actually Tested

`test_risk_evaluation_scenarios.py` implements Task 12.2's seven named scenarios, all against `RiskAssessmentTool` directly (deterministic, no LLM needed):

1. **Critical asset** — production, end-of-life, 92% utilized, contract expiring in 12 days: every relevant factor correctly flags high risk.
2. **Low-risk asset** — non-production (development), active, 10% utilized, contract >120 days out: every relevant factor correctly flags low risk.
3. **Expiring contract** — a contract 19 days from expiry correctly lands in the `<30 days` renewal window.
4. **EOL asset** — `is_end_of_life=True` is a real, correct fact; `eol_date_evidence_available=False`, never fabricated (same documented gap as Phase 10).
5. **High utilization** — 95% utilization correctly flags `is_high_utilization=True` against the 85% threshold.
6. **Missing evidence** — two variants: (a) an asset with no capacity data and no contract correctly reports `capacity`, `contract`, and `renewal_timing` as unavailable; (b) an empty knowledge base correctly reports `policy` as unavailable.
7. **Conflicting evidence** — the deliberately-conflicting renewal-notice-period document pair from Phase 11 (60 days vs. 45/90 days) is retrieved together by the Policy factor, and `multiple_sources_conflict_possible=True` is set rather than silently resolving to one figure.

`test_risk_assessment_tool.py` additionally covers: missing asset, all 8 factors present, deterministic repeated assessment, `_run()` dispatch and controlled errors (invalid UUID, missing asset).

## Security — Reviewed for This Phase's Actual Scope

`git status` confirmed clean before commit. New source/test files scanned for API-key/password/secret/private-key patterns — none found (only the string `OPENAI_API_KEY` as an environment-variable name in a test). `RiskAssessmentTool` performs no HTTP calls, no raw SQL, no `eval`/`exec`; all database access is ORM-only, delegated to already-security-reviewed Tools (Phases 5-10); the Policy factor's ChromaDB query is the same real, local, already-security-reviewed retrieval path as Phase 11.

## Scope

Exactly Tasks 12.1 and 12.2, as implemented.

## Out of Scope (confirmed not implemented in this phase)

Cost Optimization Agent (Phase 13) through Agent Visualization (Phase 20). No FastAPI route for risk assessment was added. No `business_criticality` ORM field was added.

## Dependencies

Phases 1-11 (all complete and approved). Directly composes `AssetInventoryTool` (Phase 5), `ContractTool` (Phase 7), `CapacityTool` (Phase 9), `RenewalMonitoringTool` (Phase 8), `VendorTool` (Phase 10), and `RAGTool` (Phase 11).

## Future Considerations

If a future phase adds a real LLM API key, `crew.kickoff()` for the Risk Analyst Agent should be run for the first time and its `overall_risk_level` output validated against `RiskAssessment`. If a future phase is explicitly authorized to add a `business_criticality` field, `_business_criticality_factor()` should be revisited to use it instead of deriving from `Asset.environment`.
